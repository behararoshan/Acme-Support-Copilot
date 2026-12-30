"""FastAPI application entry point."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.customers import router as customers_router
from app.api.orders import router as orders_router
from app.api.tickets import router as tickets_router
from app.db import Base, engine, SessionLocal
from app.seed import load_seed


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Create tables and seed the database at startup."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        load_seed(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="Acme Support Copilot",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(customers_router)
app.include_router(orders_router)
app.include_router(tickets_router)


@app.get("/health")
def health() -> dict[str, str]:
    """Report application health."""
    return {"status": "ok"}
