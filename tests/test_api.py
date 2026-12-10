"""End-to-end API tests. Network calls are replaced with fakes, the database is real
(SQLite locally, PostgreSQL in CI)."""

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("sqlalchemy")

from fastapi.testclient import TestClient  # noqa: E402

from app import scraper  # noqa: E402
from app.db import Base, engine  # noqa: E402
from app.main import app  # noqa: E402

COMPETITOR_PAGE = "https://competitor.example.com/p/widget"
COMPETITOR_IMAGE = "https://competitor-cdn.example.com/widget.jpg"


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture
def fake_web(monkeypatch):
    """Map URL -> bytes. Tests register what each URL returns."""
    pages: dict[str, bytes] = {}

    def fake_fetch_bytes(url: str) -> bytes:
        if url not in pages:
            raise RuntimeError(f"404 {url}")
        return pages[url]

    monkeypatch.setattr(scraper, "fetch_bytes", fake_fetch_bytes)
    monkeypatch.setattr(scraper, "fetch_text", lambda url: fake_fetch_bytes(url).decode())
    return pages


@pytest.fixture
def client():
    return TestClient(app)


def _add_product(client, fake_web, image_bytes, sku, seed):
    url = f"https://our-store.example.com/{sku}.png"
    fake_web[url] = image_bytes(seed=seed, size=512)
    resp = client.post("/products", json={"sku": sku, "title": sku.title(), "image_url": url})
    assert resp.status_code == 201, resp.text
    return resp.json()


def _competitor_page(fake_web, image_bytes, seed):
    fake_web[COMPETITOR_PAGE] = (
        f'<html><head><meta property="og:image" content="{COMPETITOR_IMAGE}"></head></html>'
    ).encode()
    fake_web[COMPETITOR_IMAGE] = image_bytes(seed=seed, size=200, fmt="JPEG")


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_duplicate_sku_returns_409(client, fake_web, image_bytes):
    _add_product(client, fake_web, image_bytes, "widget", seed=1)
    resp = client.post(
        "/products",
        json={"sku": "widget", "title": "Again", "image_url": "https://our-store.example.com/widget.png"},
    )
    assert resp.status_code == 409


def test_match_creates_pending_proposal_for_correct_product(client, fake_web, image_bytes):
    _add_product(client, fake_web, image_bytes, "lamp", seed=4)
    widget = _add_product(client, fake_web, image_bytes, "widget", seed=1)
    _competitor_page(fake_web, image_bytes, seed=1)

    resp = client.post("/match", json={"landing_page_url": COMPETITOR_PAGE})

    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["matched"] is True
    assert body["competitor_image_url"] == COMPETITOR_IMAGE
    assert body["proposal"]["product_id"] == widget["id"]
    assert body["proposal"]["status"] == "pending"


def test_no_match_does_not_create_proposal(client, fake_web, image_bytes):
    _add_product(client, fake_web, image_bytes, "lamp", seed=4)
    _competitor_page(fake_web, image_bytes, seed=1)

    body = client.post("/match", json={"landing_page_url": COMPETITOR_PAGE}).json()

    assert body["matched"] is False
    assert client.get("/proposals").json() == []


def test_page_without_image_returns_422(client, fake_web):
    fake_web[COMPETITOR_PAGE] = b"<html><body>No images here</body></html>"
    resp = client.post("/match", json={"landing_page_url": COMPETITOR_PAGE})
    assert resp.status_code == 422


def test_unreachable_page_returns_502(client, fake_web):
    resp = client.post("/match", json={"landing_page_url": "https://down.example.com/"})
    assert resp.status_code == 502


def test_approve_then_second_review_is_rejected(client, fake_web, image_bytes):
    _add_product(client, fake_web, image_bytes, "widget", seed=1)
    _competitor_page(fake_web, image_bytes, seed=1)
    proposal_id = client.post("/match", json={"landing_page_url": COMPETITOR_PAGE}).json()["proposal"]["id"]

    approved = client.post(f"/proposals/{proposal_id}/approve", json={"reviewer": "maria"})
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
    assert approved.json()["reviewed_by"] == "maria"

    again = client.post(f"/proposals/{proposal_id}/reject", json={"reviewer": "maria"})
    assert again.status_code == 409


def test_review_unknown_proposal_returns_404(client):
    resp = client.post("/proposals/999/approve", json={"reviewer": "maria"})
    assert resp.status_code == 404


def test_filter_proposals_by_status(client, fake_web, image_bytes):
    _add_product(client, fake_web, image_bytes, "widget", seed=1)
    _competitor_page(fake_web, image_bytes, seed=1)
    client.post("/match", json={"landing_page_url": COMPETITOR_PAGE})

    assert len(client.get("/proposals", params={"status_filter": "pending"}).json()) == 1
    assert client.get("/proposals", params={"status_filter": "approved"}).json() == []
