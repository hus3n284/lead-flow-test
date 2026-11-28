import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.providers.csv_provider import CsvProvider
from app.services import discovery_service


@pytest.fixture()
def client(monkeypatch):
    """A test client with a fresh in-memory database and only the CSV source."""
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    # Tests must never depend on the internet.
    monkeypatch.setattr(discovery_service, "get_providers", lambda: [CsvProvider()])

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    engine.dispose()


def login_headers(client, email="user@example.com"):
    client.post("/api/auth/register",
                json={"name": "Test", "email": email, "password": "secret123"})
    response = client.post("/api/auth/login",
                           json={"email": email, "password": "secret123"})
    return {"Authorization": "Bearer " + response.json()["access_token"]}


@pytest.fixture()
def headers(client):
    return login_headers(client)