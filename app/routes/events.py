"""Routes for event ingestion."""

from __future__ import annotations

import uuid
from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from starlette.status import (
    HTTP_201_CREATED,
    HTTP_400_BAD_REQUEST,
    HTTP_404_NOT_FOUND,
)

from app.database import get_db
from app.models.event import Event
from app.schemas import AckResponse, ErrorCodes, EventCreate, EventResponse
from app.utils.metrics import metrics

router = APIRouter(prefix="/events", tags=["events"])


@router.post(
    "",
    response_model=EventResponse,
    status_code=HTTP_201_CREATED,
    responses={
        HTTP_400_BAD_REQUEST: {
            "description": "Invalid payload",
            "content": {
                "application/json": {
                    "example": {
                        "error": {
                            "code": ErrorCodes.INVALID_PAYLOAD,
                            "message": "Field 'event_type' is required",
                        }
                    }
                }
            },
        }
    },
)
def create_event(
    request: Request,
    event_data: EventCreate,
    db: Session = Depends(get_db),
) -> EventResponse:
    """Ingest a new event into zAPI."""
    api_key_uuid = uuid.UUID(str(request.state.api_key_id))

    event = Event(
        api_key_id=api_key_uuid,
        event_type=event_data.event_type,
        payload=event_data.payload,
        status="pending",
    )
    db.add(event)
    db.commit()
    db.refresh(event)

    metrics.increment("events_ingested_total")

    return EventResponse.model_validate(event)


@router.post(
    "/{event_id}/ack",
    response_model=AckResponse,
    responses={
        HTTP_404_NOT_FOUND: {
            "description": "Event not found or not owned by requesting API key",
            "content": {
                "application/json": {
                    "example": {
                        "error": {
                            "code": ErrorCodes.NOT_FOUND,
                            "message": "Event not found",
                        }
                    }
                }
            },
        }
    },
)
def acknowledge_event(
    request: Request,
    event_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> AckResponse | JSONResponse:
    """Acknowledge an event belonging to the authenticated API key."""
    api_key_uuid = uuid.UUID(str(request.state.api_key_id))

    event = (
        db.query(Event)
        .filter(Event.id == event_id, Event.api_key_id == api_key_uuid)
        .first()
    )

    if event is None:
        return JSONResponse(
            status_code=HTTP_404_NOT_FOUND,
            content={
                "error": {
                    "code": ErrorCodes.NOT_FOUND,
                    "message": "Event not found",
                }
            },
        )

    status_changed = event.status != "acknowledged"
    event.status = "acknowledged"
    db.commit()
    db.refresh(event)

    if status_changed:
        metrics.increment("events_acknowledged_total")

    return AckResponse.model_validate(event)


