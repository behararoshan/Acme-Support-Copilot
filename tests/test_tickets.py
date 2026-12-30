"""Tests for ticket endpoints."""

import pytest


def _ticket_payload(customer_id, **overrides):
    payload = {
        "customer_id": customer_id,
        "subject": "Order help",
        "message": "Please help with my order.",
    }
    payload.update(overrides)
    return payload


def _create_ticket(client, customer_id):
    return client.post("/tickets", json=_ticket_payload(customer_id))


def _unknown_ticket_id(seed):
    return max(ticket["id"] for ticket in seed["tickets"]) + 1


def test_create_ticket_without_order_uses_defaults(client, seed):
    customer_id = seed["customers"][0]["id"]

    response = _create_ticket(client, customer_id)

    assert response.status_code == 201
    assert response.json()["status"] == "open"
    assert response.json()["channel"] == "email"
    assert response.json()["priority"] == "medium"
    assert response.json()["order_id"] is None


def test_create_ticket_with_customers_own_order(client, seed):
    order = seed["orders"][0]
    response = client.post(
        "/tickets",
        json=_ticket_payload(order["customer_id"], order_id=order["id"]),
    )

    assert response.status_code == 201
    assert response.json()["customer_id"] == order["customer_id"]
    assert response.json()["order_id"] == order["id"]


def test_create_ticket_for_unknown_customer_returns_404(client, seed):
    customer_id = max(customer["id"] for customer in seed["customers"]) + 1

    response = _create_ticket(client, customer_id)

    assert response.status_code == 404
    assert response.json()["detail"] == "Customer not found"


def test_create_ticket_for_unknown_order_returns_404(client, seed):
    customer_id = seed["customers"][0]["id"]

    response = client.post(
        "/tickets",
        json=_ticket_payload(customer_id, order_id="A-999999"),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Order not found for this customer"


def test_create_ticket_for_another_customers_order_returns_404(client, seed):
    order = seed["orders"][0]
    customer_id = next(
        customer["id"]
        for customer in seed["customers"]
        if customer["id"] != order["customer_id"]
    )

    response = client.post(
        "/tickets",
        json=_ticket_payload(customer_id, order_id=order["id"]),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Order not found for this customer"


@pytest.mark.parametrize(
    "overrides",
    [
        {"subject": "ab"},
        {"message": "help"},
        {"channel": "sms"},
        {"priority": "urgent"},
    ],
)
def test_create_ticket_rejects_invalid_fields(client, seed, overrides):
    response = client.post(
        "/tickets",
        json=_ticket_payload(seed["customers"][0]["id"], **overrides),
    )

    assert response.status_code == 422


def test_new_ticket_appears_first_in_customer_ticket_list(client, seed):
    customer_id = seed["customers"][0]["id"]
    created = _create_ticket(client, customer_id)
    listed = client.get("/tickets", params={"customer_id": customer_id})

    assert created.status_code == 201
    assert listed.status_code == 200
    assert listed.json()["items"][0]["id"] == created.json()["id"]


def test_list_tickets_filters_by_status(client, seed):
    status = seed["tickets"][0]["status"]
    expected = [ticket for ticket in seed["tickets"] if ticket["status"] == status]

    response = client.get("/tickets", params={"status": status})

    assert response.status_code == 200
    assert response.json()["total"] == len(expected)


def test_list_tickets_filters_by_priority(client, seed):
    priority = seed["tickets"][0]["priority"]
    expected = [ticket for ticket in seed["tickets"] if ticket["priority"] == priority]

    response = client.get("/tickets", params={"priority": priority})

    assert response.status_code == 200
    assert response.json()["total"] == len(expected)


def test_list_tickets_filters_by_customer_id(client, seed):
    customer_id = seed["tickets"][0]["customer_id"]
    expected = [
        ticket for ticket in seed["tickets"] if ticket["customer_id"] == customer_id
    ]

    response = client.get("/tickets", params={"customer_id": customer_id})

    assert response.status_code == 200
    assert response.json()["total"] == len(expected)


def test_list_tickets_combines_all_filters(client, seed):
    ticket = seed["tickets"][0]
    expected = [
        candidate
        for candidate in seed["tickets"]
        if candidate["status"] == ticket["status"]
        and candidate["priority"] == ticket["priority"]
        and candidate["customer_id"] == ticket["customer_id"]
    ]

    response = client.get(
        "/tickets",
        params={
            "status": ticket["status"],
            "priority": ticket["priority"],
            "customer_id": ticket["customer_id"],
        },
    )

    assert response.status_code == 200
    assert response.json()["total"] == len(expected)


def test_list_tickets_rejects_invalid_filters(client):
    for params in ({"status": "invalid"}, {"priority": "urgent"}):
        response = client.get("/tickets", params=params)
        assert response.status_code == 422


def test_get_ticket(client, seed):
    expected = seed["tickets"][0]

    response = client.get(f"/tickets/{expected['id']}")

    assert response.status_code == 200
    assert response.json()["id"] == expected["id"]


def test_get_unknown_ticket_returns_404(client, seed):
    response = client.get(f"/tickets/{_unknown_ticket_id(seed)}")

    assert response.status_code == 404
    assert response.json()["detail"] == "Ticket not found"


def test_ticket_status_transitions_to_closed(client, seed):
    created = _create_ticket(client, seed["customers"][0]["id"])
    ticket_id = created.json()["id"]

    for status in ("in_progress", "resolved", "closed"):
        response = client.patch(
            f"/tickets/{ticket_id}/status",
            json={"status": status},
        )
        assert response.status_code == 200
        assert response.json()["status"] == status


@pytest.mark.parametrize("status", ["open", "closed"])
def test_closed_ticket_rejects_every_status_change(client, seed, status):
    created = _create_ticket(client, seed["customers"][0]["id"])
    ticket_id = created.json()["id"]
    for next_status in ("in_progress", "resolved", "closed"):
        client.patch(
            f"/tickets/{ticket_id}/status",
            json={"status": next_status},
        )

    response = client.patch(
        f"/tickets/{ticket_id}/status",
        json={"status": status},
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Closed tickets cannot be reopened"


def test_update_ticket_with_unknown_status_returns_422(client, seed):
    ticket_id = seed["tickets"][0]["id"]

    response = client.patch(
        f"/tickets/{ticket_id}/status",
        json={"status": "unknown"},
    )

    assert response.status_code == 422


def test_update_unknown_ticket_returns_404(client, seed):
    response = client.patch(
        f"/tickets/{_unknown_ticket_id(seed)}/status",
        json={"status": "resolved"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Ticket not found"
