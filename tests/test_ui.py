"""Tests for the Acme Support Desk API client."""

import pytest

from ui.api_client import AcmeClient, ApiError, NEXT_ORDER_STATUS


def test_next_order_status():
    assert NEXT_ORDER_STATUS == {
        "placed": "shipped",
        "shipped": "delivered",
        "delivered": "returned",
        "returned": "refunded",
        "refunded": None,
    }


def test_ticket_counts_match_seed(client, seed):
    acme = AcmeClient(client)

    counts = acme.ticket_counts()

    expected = {
        status: sum(ticket["status"] == status for ticket in seed["tickets"])
        for status in ("open", "in_progress", "resolved", "closed")
    }
    assert counts == expected


def test_empty_filters_are_not_sent(client):
    acme = AcmeClient(client)

    customers = acme.list_customers(city="", page=1, page_size=20)
    tickets = acme.list_tickets(
        status="",
        priority="",
        customer_id=None,
        page=1,
        page_size=20,
    )
    orders = acme.search_orders(
        status="",
        customer_id=None,
        date_from="",
        date_to="",
    )

    assert customers["total"] == 200
    assert tickets["total"] == 300
    assert orders["total"] == 1000


def test_get_missing_order_raises_api_error(client):
    acme = AcmeClient(client)

    with pytest.raises(ApiError) as exc_info:
        acme.get_order("A-missing")

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Order not found"


def test_create_ticket_422_names_subject_field(client, seed):
    acme = AcmeClient(client)

    with pytest.raises(ApiError) as exc_info:
        acme.create_ticket(
            {
                "customer_id": seed["customers"][0]["id"],
                "subject": "ab",
                "message": "A valid support message",
            }
        )

    assert exc_info.value.status_code == 422
    assert "subject" in exc_info.value.detail


def test_closed_ticket_cannot_be_reopened(client, seed):
    acme = AcmeClient(client)
    customer_id = seed["customers"][0]["id"]
    ticket = acme.create_ticket(
        {
            "customer_id": customer_id,
            "subject": "Order help",
            "message": "Please help with my order.",
        }
    )

    for status in ("in_progress", "resolved", "closed"):
        ticket = acme.update_ticket_status(ticket["id"], status)
    assert ticket["status"] == "closed"

    with pytest.raises(ApiError) as exc_info:
        acme.update_ticket_status(ticket["id"], "open")

    assert exc_info.value.status_code == 409
    assert exc_info.value.detail == "Closed tickets cannot be reopened"


def test_app_is_reachable_error(monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("ACME_API_URL", "http://127.0.0.1:59999")
    app = AppTest.from_file("ui/streamlit_app.py").run(timeout=10)

    assert not app.exception
    assert any(
        "Cannot reach the API at http://127.0.0.1:59999" in error.value
        for error in app.error
    )
