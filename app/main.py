from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import scraper
from app.db import Base, engine, get_session
from app.matcher import best_match, dhash
from app.models import MatchProposal, Product, ProposalStatus
from app.schemas import (
    MatchRequest,
    MatchResult,
    ProductCreate,
    ProductOut,
    ProposalOut,
    ReviewRequest,
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Ad Product Matcher", version="0.1.0", lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/products", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(payload: ProductCreate, session: Session = Depends(get_session)):
    image_url = str(payload.image_url)
    try:
        image_hash = dhash(scraper.fetch_bytes(image_url))
    except Exception as exc:
        raise HTTPException(422, f"Could not load image: {exc}")

    product = Product(sku=payload.sku, title=payload.title, image_url=image_url, image_hash=image_hash)
    session.add(product)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, f"SKU {payload.sku} already exists")
    return product


@app.get("/products", response_model=list[ProductOut])
def list_products(session: Session = Depends(get_session)):
    return session.scalars(select(Product).order_by(Product.id)).all()


@app.post("/match", response_model=MatchResult)
def match_landing_page(payload: MatchRequest, session: Session = Depends(get_session)):
    """Open the landing page behind a competitor ad, find its product image,
    compare it with our catalog, and store a pending proposal if one matches."""
    page_url = str(payload.landing_page_url)
    try:
        html = scraper.fetch_text(page_url)
    except Exception as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Could not load landing page: {exc}")

    image_url = scraper.extract_product_image_url(html, page_url)
    if image_url is None:
        raise HTTPException(422, "No product image found on page")

    try:
        target_hash = dhash(scraper.fetch_bytes(image_url))
    except Exception as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Could not load product image: {exc}")

    catalog = session.execute(select(Product.id, Product.image_hash)).all()
    candidate = best_match(target_hash, [(row.id, row.image_hash) for row in catalog])
    if candidate is None:
        return MatchResult(matched=False, competitor_image_url=image_url)

    proposal = MatchProposal(
        landing_page_url=page_url,
        competitor_image_url=image_url,
        product_id=candidate.product_id,
        score=candidate.score,
    )
    session.add(proposal)
    session.commit()
    return MatchResult(
        matched=True,
        competitor_image_url=image_url,
        proposal=ProposalOut.model_validate(proposal),
    )


@app.get("/proposals", response_model=list[ProposalOut])
def list_proposals(
    status_filter: ProposalStatus | None = None, session: Session = Depends(get_session)
):
    query = select(MatchProposal).order_by(MatchProposal.id.desc())
    if status_filter is not None:
        query = query.where(MatchProposal.status == status_filter)
    return session.scalars(query).all()


def _review(proposal_id: int, new_status: ProposalStatus, reviewer: str, session: Session):
    proposal = session.get(MatchProposal, proposal_id)
    if proposal is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Proposal not found")
    if proposal.status != ProposalStatus.pending:
        raise HTTPException(
            status.HTTP_409_CONFLICT, f"Proposal already {proposal.status.value}"
        )
    proposal.status = new_status
    proposal.reviewed_by = reviewer
    proposal.reviewed_at = datetime.now(timezone.utc)
    session.commit()
    return proposal


@app.post("/proposals/{proposal_id}/approve", response_model=ProposalOut)
def approve(proposal_id: int, payload: ReviewRequest, session: Session = Depends(get_session)):
    return _review(proposal_id, ProposalStatus.approved, payload.reviewer, session)


@app.post("/proposals/{proposal_id}/reject", response_model=ProposalOut)
def reject(proposal_id: int, payload: ReviewRequest, session: Session = Depends(get_session)):
    return _review(proposal_id, ProposalStatus.rejected, payload.reviewer, session)
