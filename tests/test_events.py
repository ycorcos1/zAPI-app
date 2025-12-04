"""Tests for the event ingestion endpoint."""

from __future__ import annotations

import uuid

from app.models.event import Event


class TestCreateEvent:
    """Behavioral tests covering POST /events."""

    def test_create_event_success(self, client, auth_headers):
        """Valid event creation returns 201 with event details."""
        response = client.post(
            "/events",
            json={"event_type": "user.created", "payload": {"user_id": "abc123"}},
            headers=auth_headers,
        )

        assert response.status_code == 201
        data = response.json()

        assert data["event_type"] == "user.created"
        assert data["status"] == "pending"
        assert "id" in data
        assert "created_at" in data
        # Validate UUID format
        uuid.UUID(data["id"])

    def test_create_event_missing_event_type(self, client, auth_headers):
        """Missing event_type returns standardized INVALID_PAYLOAD error."""
        response = client.post(
            "/events",
            json={"payload": {"user_id": "abc123"}},
            headers=auth_headers,
        )

        assert response.status_code == 400
        body = response.json()
        assert body["error"]["code"] == "INVALID_PAYLOAD"
        assert "event_type" in body["error"]["message"]

    def test_create_event_missing_payload(self, client, auth_headers):
        """Missing payload returns standardized INVALID_PAYLOAD error."""
        response = client.post(
            "/events",
            json={"event_type": "user.created"},
            headers=auth_headers,
        )

        assert response.status_code == 400
        body = response.json()
        assert body["error"]["code"] == "INVALID_PAYLOAD"
        assert "payload" in body["error"]["message"]

    def test_create_event_empty_body(self, client, auth_headers):
        """Empty request body returns validation error."""
        response = client.post(
            "/events",
            json={},
            headers=auth_headers,
        )

        assert response.status_code == 400

    def test_create_event_invalid_payload_type(self, client, auth_headers):
        """Non-object payload returns validation error."""
        response = client.post(
            "/events",
            json={"event_type": "user.created", "payload": "not-an-object"},
            headers=auth_headers,
        )

        assert response.status_code == 400
        body = response.json()
        assert body["error"]["code"] == "INVALID_PAYLOAD"

    def test_create_event_unauthenticated(self, client):
        """Request without authentication returns 401."""
        response = client.post(
            "/events",
            json={"event_type": "user.created", "payload": {"user_id": "abc123"}},
        )

        assert response.status_code == 401
        assert response.json()["error"]["code"] == "UNAUTHORIZED"

    def test_create_event_persisted_to_database(self, client, auth_headers, db_session):
        """Inserted event is persisted with pending status."""
        response = client.post(
            "/events",
            json={
                "event_type": "order.placed",
                "payload": {"order_id": "456", "amount": 99.99},
            },
            headers=auth_headers,
        )

        assert response.status_code == 201
        event_id = uuid.UUID(response.json()["id"])

        persisted = (
            db_session.query(Event)
            .filter(Event.id == event_id)
            .one_or_none()
        )
        assert persisted is not None
        assert persisted.event_type == "order.placed"
        assert persisted.payload == {"order_id": "456", "amount": 99.99}
        assert persisted.status == "pending"


class TestAcknowledgeEvent:
    """Behavioral tests covering POST /events/{id}/ack."""

    def test_ack_pending_event_success(
        self, client, db_session, api_key_factory
    ):
        """Acknowledging a pending event returns 200 with updated status."""
        raw_key, api_key = api_key_factory(label="ack-owner")
        headers = {"Authorization": f"Bearer {raw_key}"}

        event = Event(
            api_key_id=api_key.id,
            event_type="test.event",
            payload={"data": "value"},
            status="pending",
        )
        db_session.add(event)
        db_session.commit()

        response = client.post(f"/events/{event.id}/ack", headers=headers)

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(event.id)
        assert data["status"] == "acknowledged"
        assert "updated_at" in data

    def test_ack_is_idempotent(self, client, db_session, api_key_factory):
        """Multiple acks on the same event succeed without error."""
        raw_key, api_key = api_key_factory(label="idempotent-test")
        headers = {"Authorization": f"Bearer {raw_key}"}

        event = Event(
            api_key_id=api_key.id,
            event_type="test.event",
            payload={},
            status="pending",
        )
        db_session.add(event)
        db_session.commit()

        first = client.post(f"/events/{event.id}/ack", headers=headers)
        assert first.status_code == 200
        assert first.json()["status"] == "acknowledged"

        second = client.post(f"/events/{event.id}/ack", headers=headers)
        assert second.status_code == 200
        assert second.json()["status"] == "acknowledged"

    def test_ack_cross_key_returns_404(
        self, client, db_session, api_key_factory
    ):
        """Acking an event owned by another API key returns 404."""
        owner_raw, owner_api_key = api_key_factory(label="owner")
        attacker_raw, _ = api_key_factory(label="attacker")
        attacker_headers = {"Authorization": f"Bearer {attacker_raw}"}

        event = Event(
            api_key_id=owner_api_key.id,
            event_type="secret.event",
            payload={"sensitive": True},
            status="pending",
        )
        db_session.add(event)
        db_session.commit()

        response = client.post(
            f"/events/{event.id}/ack", headers=attacker_headers
        )

        assert response.status_code == 404
        body = response.json()
        assert body["error"]["code"] == "NOT_FOUND"

    def test_ack_nonexistent_event_returns_404(
        self, client, auth_headers
    ):
        """Acking a non-existent event ID returns 404."""
        fake_id = uuid.uuid4()
        response = client.post(f"/events/{fake_id}/ack", headers=auth_headers)

        assert response.status_code == 404
        body = response.json()
        assert body["error"]["code"] == "NOT_FOUND"

    def test_ack_unauthenticated_returns_401(
        self, client, db_session, api_key_factory
    ):
        """Request without authentication returns 401."""
        _, api_key = api_key_factory(label="no-auth-test")

        event = Event(
            api_key_id=api_key.id,
            event_type="test.event",
            payload={},
            status="pending",
        )
        db_session.add(event)
        db_session.commit()

        response = client.post(f"/events/{event.id}/ack")

        assert response.status_code == 401
        assert response.json()["error"]["code"] == "UNAUTHORIZED"

    def test_ack_persists_status_change(
        self, client, db_session, api_key_factory
    ):
        """After ack, event status is persisted as acknowledged in the DB."""
        raw_key, api_key = api_key_factory(label="persist-test")
        headers = {"Authorization": f"Bearer {raw_key}"}

        event = Event(
            api_key_id=api_key.id,
            event_type="test.event",
            payload={},
            status="pending",
        )
        db_session.add(event)
        db_session.commit()
        event_id = event.id

        response = client.post(f"/events/{event_id}/ack", headers=headers)
        assert response.status_code == 200

        db_session.expire_all()
        persisted = (
            db_session.query(Event)
            .filter(Event.id == event_id)
            .one()
        )
        assert persisted.status == "acknowledged"

