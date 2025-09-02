"""
Pydantic models representing click analytics documents.

Each click event is stored in the analytics collection and contains
information about the request that triggered the redirect.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional, Dict

from pydantic import BaseModel, Field


class ClickEvent(BaseModel):
    slug: str = Field(..., description="Slug associated with the click")
    timestamp: datetime = Field(..., description="Time when the click occurred")
    ip: Optional[str] = Field(None, description="IP address of the requester")
    user_agent: Optional[str] = Field(None, description="User agent string")
    referer: Optional[str] = Field(None, description="Referer header, if any")
    location: Optional[Dict[str, str]] = Field(
        None, description="Geolocation information derived from the IP address"
    )

    class Config:
        orm_mode = True
        json_encoders = {
            datetime: lambda dt: dt.isoformat(),
        }