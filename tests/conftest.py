import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, SessionLocal, get_db

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
from app.main import app
from app.models.api_key import ApiKey
from app.services.auth import generate_api_key, hash_api_key

# In-memory SQLite for testing with transaction rollback
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db_session():
    """Create tables and yield a session that rolls back after each test."""
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session):
    """Test client with overridden database dependency."""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    app.state.session_factory = lambda: db_session
    app.state.session_factory_close = False
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    app.state.session_factory = SessionLocal
    app.state.session_factory_close = True


@pytest.fixture
def api_key_factory(db_session):
    """Factory fixture for creating API keys in the database."""

    def _create_api_key(*, label: str | None = None, active: bool = True):
        raw_key = generate_api_key()
        api_key = ApiKey(
            key_hash=hash_api_key(raw_key),
            label=label,
            active=active,
        )
        db_session.add(api_key)
        db_session.commit()
        return raw_key, api_key

    return _create_api_key


@pytest.fixture
def auth_headers(api_key_factory):
    """Return Authorization headers for a valid API key."""
    raw_key, _ = api_key_factory(label="test-key")
    return {"Authorization": f"Bearer {raw_key}"}

