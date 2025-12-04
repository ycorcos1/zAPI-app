"""Pydantic schemas for event ingestion."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class EventCreate(BaseModel):
    """Request payload for POST /events."""

    event_type: str = Field(
        ...,
        min_length=1,
        description="Type or category of the event.",
    )
    payload: Dict[str, Any] = Field(
        ...,
        description="Arbitrary JSON payload describing the event.",
    )


class EventResponse(BaseModel):
    """Response body returned after successful event ingestion."""

    id: UUID
    event_type: str
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AckResponse(BaseModel):
    """Response body returned after successful event acknowledgment."""

    id: UUID
    status: str
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class InboxEventItem(BaseModel):
    """Single event item returned from the inbox endpoint."""

    id: UUID
    event_type: str
    payload: Dict[str, Any]
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class InboxResponse(BaseModel):
    """Response envelope for GET /inbox."""

    events: List[InboxEventItem]
    next_cursor: Optional[str] = None


