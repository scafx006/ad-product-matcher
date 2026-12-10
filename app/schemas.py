from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from app.models import ProposalStatus


class ProductCreate(BaseModel):
    sku: str = Field(min_length=1, max_length=64)
    title: str = Field(min_length=1, max_length=255)
    image_url: HttpUrl


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sku: str
    title: str
    image_url: str
    image_hash: str


class MatchRequest(BaseModel):
    landing_page_url: HttpUrl


class MatchResult(BaseModel):
    matched: bool
    competitor_image_url: str
    proposal: "ProposalOut | None" = None


class ProposalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    landing_page_url: str
    competitor_image_url: str
    product_id: int
    score: float
    status: ProposalStatus
    reviewed_by: str | None
    created_at: datetime
    reviewed_at: datetime | None


class ReviewRequest(BaseModel):
    reviewer: str = Field(min_length=1, max_length=255)


MatchResult.model_rebuild()
