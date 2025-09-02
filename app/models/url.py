"""
Pydantic models representing URL documents stored in MongoDB.

These models are used both for validation and for serialising MongoDB
documents.  We avoid storing the raw `ObjectId` in API responses and instead
represent document IDs as strings.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, AnyHttpUrl, Field


class URLDocument(BaseModel):
    """Represents a shortened URL document stored in MongoDB."""

    slug: str = Field(..., description="Unique slug identifying the shortened URL")
    target_url: AnyHttpUrl = Field(..., description="The original long URL")
    created_at: datetime = Field(..., description="Timestamp when the URL was created")
    expires_at: Optional[datetime] = Field(None, description="When the URL expires and becomes invalid")
    custom_alias: Optional[str] = Field(None, description="User‑provided alias, if any")
    click_count: int = Field(0, description="Number of times the short URL has been clicked")

    class Config:
        orm_mode = True
        json_encoders = {
            datetime: lambda dt: dt.isoformat(),
        }