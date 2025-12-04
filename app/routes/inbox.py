"""Routes for inbox retrieval."""

from __future__ import annotations

import base64
import json
import uuid
from datetime import datetime
from typing import Optional, Tuple

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session
from starlette.status import HTTP_400_BAD_REQUEST

from app.database import get_db
from app.models.event import Event
from app.schemas import ErrorCodes, InboxEventItem, InboxResponse

router = APIRouter(prefix="/inbox", tags=["inbox"])

DEFAULT_LIMIT = 50
MAX_LIMIT = 100


def encode_cursor(created_at: datetime, event_id: uuid.UUID) -> str:
    """Encode a cursor from timestamp and UUID using URL-safe base64."""
    payload = json.dumps(
        {
            "created_at": created_at.isoformat(),
            "id": str(event_id),
        }
    ).encode("utf-8")
    return base64.urlsafe_b64encode(payload).decode("utf-8")


def decode_cursor(cursor: str) -> Tuple[datetime, uuid.UUID] | None:
    """Decode cursor back to timestamp and UUID tuple."""
    try:
        raw = base64.urlsafe_b64decode(cursor.encode("utf-8")).decode("utf-8")
        data = json.loads(raw)
        created_at = datetime.fromisoformat(data["created_at"])
        event_id = uuid.UUID(data["id"])
        return created_at, event_id
    except (ValueError, KeyError, json.JSONDecodeError):
        return None


@router.get("", response_model=InboxResponse)
def get_inbox(
    request: Request,
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    cursor: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> InboxResponse | JSONResponse:
    """Return pending events for the authenticated API key with pagination."""
    api_key_id = uuid.UUID(str(request.state.api_key_id))

    query = (
        db.query(Event)
        .filter(Event.api_key_id == api_key_id, Event.status == "pending")
        .order_by(Event.created_at.asc(), Event.id.asc())
    )

    if cursor:
        decoded = decode_cursor(cursor)
        if decoded is None:
            return JSONResponse(
                status_code=HTTP_400_BAD_REQUEST,
                content={
                    "error": {
                        "code": ErrorCodes.INVALID_CURSOR,
                        "message": "Invalid pagination cursor",
                    }
                },
            )
        cursor_created_at, cursor_id = decoded
        query = query.filter(
            or_(
                Event.created_at > cursor_created_at,
                and_(
                    Event.created_at == cursor_created_at,
                    Event.id > cursor_id,
                ),
            )
        )

    events = query.limit(limit + 1).all()

    next_cursor = None
    if len(events) > limit:
        last_event = events[limit - 1]
        next_cursor = encode_cursor(last_event.created_at, last_event.id)
        events = events[:limit]

    return InboxResponse(
        events=[InboxEventItem.model_validate(event) for event in events],
        next_cursor=next_cursor,
    )


