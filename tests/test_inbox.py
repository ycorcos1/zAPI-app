"""Tests for the inbox retrieval endpoint."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta

import pytest

from app.models.event import Event


class TestGetInbox:
    """Behavioral coverage for GET /inbox."""

    def test_returns_pending_events_for_authenticated_key(
        self, client, db_session, api_key_factory
    ):
        raw_key, api_key = api_key_factory(label="consumer-key")
        other_raw_key, other_api_key = api_key_factory(label="other-key")

        headers = {"Authorization": f"Bearer {raw_key}"}

        # Events for the authenticated key
        event_a = Event(
            api_key_id=api_key.id,
            event_type="account.created",
            payload={"id": "1"},
            status="pending",
            created_at=datetime.utcnow() - timedelta(minutes=2),
        )
        event_b = Event(
            api_key_id=api_key.id,
            event_type="account.updated",
            payload={"id": "2"},
            status="pending",
            created_at=datetime.utcnow() - timedelta(minutes=1),
        )

        # Event for a different key that should not appear
        foreign_event = Event(
            api_key_id=other_api_key.id,
            event_type="foreign.event",
            payload={"id": "foreign"},
            status="pending",
        )

        db_session.add_all([event_a, event_b, foreign_event])
        db_session.commit()

        response = client.get("/inbox", headers=headers)

        assert response.status_code == 200
        data = response.json()

        assert len(data["events"]) == 2
        returned_types = {event["event_type"] for event in data["events"]}
        assert returned_types == {"account.created", "account.updated"}
        assert data["next_cursor"] is None

    def test_excludes_acknowledged_events(self, client, db_session, api_key_factory):
        raw_key, api_key = api_key_factory(label="ack-test")
        headers = {"Authorization": f"Bearer {raw_key}"}

        pending_event = Event(
            api_key_id=api_key.id,
            event_type="pending.event",
            payload={},
            status="pending",
        )
        acknowledged_event = Event(
            api_key_id=api_key.id,
            event_type="ack.event",
            payload={},
            status="acknowledged",
        )
        db_session.add_all([pending_event, acknowledged_event])
        db_session.commit()

        response = client.get("/inbox", headers=headers)

        assert response.status_code == 200
        data = response.json()
        assert len(data["events"]) == 1
        assert data["events"][0]["event_type"] == "pending.event"

    def test_returns_empty_list_when_inbox_empty(self, client, auth_headers):
        response = client.get("/inbox", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert data["events"] == []
        assert data["next_cursor"] is None

    def test_requires_authentication(self, client):
        response = client.get("/inbox")

        assert response.status_code == 401
        assert response.json()["error"]["code"] == "UNAUTHORIZED"

    def test_respects_limit(
        self, client, db_session, api_key_factory
    ):
        raw_key, api_key = api_key_factory(label="limit-test")
        headers = {"Authorization": f"Bearer {raw_key}"}

        events = [
            Event(
                api_key_id=api_key.id,
                event_type=f"event.{i}",
                payload={"idx": i},
                status="pending",
            )
            for i in range(5)
        ]
        db_session.add_all(events)
        db_session.commit()

        response = client.get("/inbox?limit=2", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data["events"]) == 2
        assert data["next_cursor"] is not None

    def test_cursor_paginates_results(
        self, client, db_session, api_key_factory
    ):
        raw_key, api_key = api_key_factory(label="cursor-test")
        headers = {"Authorization": f"Bearer {raw_key}"}

        base_time = datetime.utcnow()
        events = []
        for i in range(5):
            events.append(
                Event(
                    api_key_id=api_key.id,
                    event_type=f"event.{i}",
                    payload={"idx": i},
                    status="pending",
                    created_at=base_time + timedelta(seconds=i),
                )
            )
        db_session.add_all(events)
        db_session.commit()

        first_page = client.get("/inbox?limit=2", headers=headers).json()
        assert len(first_page["events"]) == 2
        cursor = first_page["next_cursor"]
        assert cursor is not None

        second_page = client.get(
            f"/inbox?limit=2&cursor={cursor}", headers=headers
        ).json()

        assert len(second_page["events"]) == 2
        ids_first = {item["id"] for item in first_page["events"]}
        ids_second = {item["id"] for item in second_page["events"]}
        assert ids_first.isdisjoint(ids_second)

    def test_last_page_has_null_cursor(
        self, client, db_session, api_key_factory
    ):
        raw_key, api_key = api_key_factory(label="last-page")
        headers = {"Authorization": f"Bearer {raw_key}"}

        events = [
            Event(
                api_key_id=api_key.id,
                event_type=f"event.{i}",
                payload={},
                status="pending",
            )
            for i in range(3)
        ]
        db_session.add_all(events)
        db_session.commit()

        response = client.get("/inbox?limit=10", headers=headers)
        data = response.json()

        assert response.status_code == 200
        assert len(data["events"]) == 3
        assert data["next_cursor"] is None

    def test_invalid_cursor_returns_400(self, client, auth_headers):
        response = client.get("/inbox?cursor=not-a-cursor", headers=auth_headers)

        assert response.status_code == 400
        body = response.json()
        assert body["error"]["code"] == "INVALID_CURSOR"

    def test_limit_must_be_between_one_and_hundred(self, client, auth_headers):
        too_high = client.get("/inbox?limit=101", headers=auth_headers)
        assert too_high.status_code == 400
        assert too_high.json()["error"]["code"] == "INVALID_PAYLOAD"

        too_low = client.get("/inbox?limit=0", headers=auth_headers)
        assert too_low.status_code == 400
        assert too_low.json()["error"]["code"] == "INVALID_PAYLOAD"

    def test_events_sorted_by_created_at_then_id(
        self, client, db_session, api_key_factory
    ):
        raw_key, api_key = api_key_factory(label="ordering")
        headers = {"Authorization": f"Bearer {raw_key}"}

        base_time = datetime.utcnow().replace(microsecond=0)
        event1 = Event(
            api_key_id=api_key.id,
            event_type="older",
            payload={},
            status="pending",
            created_at=base_time,
        )
        event2 = Event(
            api_key_id=api_key.id,
            event_type="newer",
            payload={},
            status="pending",
            created_at=base_time + timedelta(seconds=1),
        )
        # Same timestamp as event1 to exercise ID tiebreaker
        event3 = Event(
            api_key_id=api_key.id,
            event_type="same-time",
            payload={},
            status="pending",
            created_at=base_time,
        )

        db_session.add_all([event1, event2, event3])
        db_session.commit()

        response = client.get("/inbox", headers=headers)
        data = response.json()

        timestamps = [item["created_at"] for item in data["events"]]
        assert timestamps == sorted(timestamps)

        ids_with_same_timestamp = [
            item["id"]
            for item in data["events"]
            if item["created_at"] == base_time.isoformat()
        ]
        assert ids_with_same_timestamp == sorted(ids_with_same_timestamp)

    def test_default_limit_is_fifty(self, client, auth_headers):
        for i in range(55):
            payload = {"event_type": f"event.{i}", "payload": {"idx": i}}
            response = client.post("/events", json=payload, headers=auth_headers)
            assert response.status_code == 201

        response = client.get("/inbox", headers=auth_headers)
        data = response.json()

        assert len(data["events"]) == 50
        assert data["next_cursor"] is not None

