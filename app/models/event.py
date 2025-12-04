"""SQLAlchemy model for events ingested via zAPI."""

import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    String,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.types import JSON, TypeDecorator

from app.database import Base


class JSONBCompat(TypeDecorator):
    """Use PostgreSQL JSONB with a SQLite-compatible fallback."""

    impl = JSONB
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "sqlite":
            return dialect.type_descriptor(JSON())
        return dialect.type_descriptor(JSONB())


class Event(Base):
    """Represents an event awaiting delivery to Zapier triggers."""

    __tablename__ = "events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    api_key_id = Column(
        UUID(as_uuid=True),
        ForeignKey("api_keys.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    event_type = Column(String, nullable=False)
    payload = Column(JSONBCompat, nullable=False)
    status = Column(
        String,
        nullable=False,
        default="pending",
    )
    created_at = Column(
        DateTime(timezone=True), default=datetime.utcnow, nullable=False
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )

    api_key = relationship("ApiKey", back_populates="events")

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'acknowledged')",
            name="ck_events_status_valid",
        ),
        Index("ix_events_inbox", "api_key_id", "status", "created_at"),
    )

