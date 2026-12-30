"""Tests for seed database loading."""

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from app.db import Base
from app.models import Customer, Order, Ticket
from app.seed import load_seed


def test_load_seed_once():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    with SessionLocal() as db:
        assert load_seed(db) is True
        assert db.scalar(select(func.count()).select_from(Customer)) == 200
        assert db.scalar(select(func.count()).select_from(Order)) == 1_000
        assert db.scalar(select(func.count()).select_from(Ticket)) == 300
        assert load_seed(db) is False
