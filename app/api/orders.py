"""Order lookup, listing, and status transition endpoints."""

from datetime import date, datetime, time
from typing import Any

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.api.pagination import PageParam, PageSizeParam, paginate
from app.db import DbSession
from app.models import Order
from app.schemas import OrderOut, OrderStatus, OrderStatusUpdate, Page


ALLOWED_TRANSITIONS = {
    "placed": {"shipped"},
    "shipped": {"delivered"},
    "delivered": {"returned"},
    "returned": {"refunded"},
    "refunded": set(),
}

router = APIRouter(prefix="/orders", tags=["orders"])


@router.get("", response_model=Page[OrderOut])
def list_orders(
    db: DbSession,
    page: PageParam = 1,
    page_size: PageSizeParam = 20,
) -> dict[str, Any]:
    """List orders newest first."""
    stmt = select(Order).order_by(Order.created_at.desc(), Order.id.desc())
    return paginate(db, stmt, page, page_size)


@router.get("/search", response_model=Page[OrderOut])
def search_orders(
    db: DbSession,
    status: OrderStatus | None = None,
    customer_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    page: PageParam = 1,
    page_size: PageSizeParam = 20,
) -> dict[str, Any]:
    """Search orders by status, customer, and inclusive date range."""
    if date_from is not None and date_to is not None and date_from > date_to:
        raise HTTPException(
            status_code=422,
            detail="date_from must be on or before date_to",
        )

    stmt = select(Order)
    if status is not None:
        stmt = stmt.where(Order.status == status)
    if customer_id is not None:
        stmt = stmt.where(Order.customer_id == customer_id)
    if date_from is not None:
        stmt = stmt.where(Order.created_at >= datetime.combine(date_from, time.min))
    if date_to is not None:
        stmt = stmt.where(Order.created_at <= datetime.combine(date_to, time.max))
    stmt = stmt.order_by(Order.created_at.desc(), Order.id.desc())
    return paginate(db, stmt, page, page_size)


@router.get("/{order_id}", response_model=OrderOut)
def get_order(order_id: str, db: DbSession) -> Order:
    """Return one order by ID."""
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@router.patch("/{order_id}/status", response_model=OrderOut)
def update_order_status(
    order_id: str,
    update: OrderStatusUpdate,
    db: DbSession,
) -> Order:
    """Move an order forward by exactly one lifecycle step."""
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    if update.status not in ALLOWED_TRANSITIONS.get(order.status, set()):
        raise HTTPException(
            status_code=409,
            detail=f"Cannot change status from '{order.status}' to '{update.status}'",
        )

    order.status = update.status
    db.commit()
    db.refresh(order)
    return order
