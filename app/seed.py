"""Seed database data from the fixed JSON fixture."""

import json
from datetime import datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Customer, Order, Ticket


SEED_FILE = Path(__file__).resolve().parent.parent / "data" / "seed.json"


def load_seed(db: Session, seed_file: Path = SEED_FILE) -> bool:
    """Load seed data once, when the customers table is empty."""
    existing = db.scalar(select(Customer.id).limit(1))
    if existing is not None:
        return False

    data = json.loads(seed_file.read_text(encoding="utf-8"))

    customers = []
    for row in data["customers"]:
        values = dict(row)
        values["created_at"] = datetime.fromisoformat(values["created_at"])
        customers.append(Customer(**values))
    db.add_all(customers)
    db.flush()

    orders = []
    for row in data["orders"]:
        values = dict(row)
        values["created_at"] = datetime.fromisoformat(values["created_at"])
        orders.append(Order(**values))
    db.add_all(orders)
    db.flush()

    tickets = []
    for row in data["tickets"]:
        values = dict(row)
        values["created_at"] = datetime.fromisoformat(values["created_at"])
        tickets.append(Ticket(**values))
    db.add_all(tickets)
    db.commit()
    return True
