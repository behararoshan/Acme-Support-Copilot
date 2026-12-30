"""Shared pytest fixtures."""

import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app
from app.seed import load_seed


@pytest.fixture
def client():
    """Provide an isolated in-memory database and API client."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    db = SessionLocal()
    load_seed(db)
    db.close()

    def override_get_db():
        test_db = SessionLocal()
        try:
            yield test_db
        finally:
            test_db.close()

    app.dependency_overrides[get_db] = override_get_db
    test_client = TestClient(app)
    yield test_client
    app.dependency_overrides.clear()


@pytest.fixture(scope="session")
def seed():
    """Return the parsed seed JSON."""
    from pathlib import Path

    seed_file = Path(__file__).resolve().parent.parent / "data" / "seed.json"
    return json.loads(seed_file.read_text(encoding="utf-8"))
