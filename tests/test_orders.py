"""Tests for order endpoints."""

from datetime import datetime

import pytest


def _order_with_status(seed, status):
    return next(order for order in seed["orders"] if order["status"] == status)


def _unknown_order_id(seed):
    last_id = max(int(order["id"].split("-")[1]) for order in seed["orders"])
    return f"A-{last_id + 1}"


def test_list_orders_is_paginated_and_newest_first(client, seed):
    expected_orders = sorted(
        seed["orders"],
        key=lambda order: (datetime.fromisoformat(order["created_at"]), order["id"]),
        reverse=True,
    )

    response = client.get("/orders")

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"items", "total", "page", "page_size"}
    assert body["total"] == len(seed["orders"])
    assert body["page"] == 1
    assert body["page_size"] == 20
    assert [order["id"] for order in body["items"]] == [
        order["id"] for order in expected_orders[:20]
    ]


@pytest.mark.parametrize(
    ("params", "invalid_value"),
    [
        ({"page": 0}, "page"),
        ({"page_size": 101}, "page_size"),
    ],
)
def test_list_orders_rejects_invalid_paging(client, params, invalid_value):
    response = client.get("/orders", params=params)

    assert response.status_code == 422
    assert any(error["loc"][-1] == invalid_value for error in response.json()["detail"])


def test_get_order_a_1001(client, seed):
    expected = next(order for order in seed["orders"] if order["id"] == "A-1001")

    response = client.get("/orders/A-1001")

    assert response.status_code == 200
    assert response.json()["id"] == expected["id"]
    assert response.json()["customer_id"] == expected["customer_id"]


def test_get_unknown_order_returns_404(client, seed):
    response = client.get(f"/orders/{_unknown_order_id(seed)}")

    assert response.status_code == 404
    assert response.json()["detail"] == "Order not found"


@pytest.mark.parametrize(
    ("current_status", "next_status"),
    [
        ("placed", "shipped"),
        ("shipped", "delivered"),
        ("delivered", "returned"),
        ("returned", "refunded"),
    ],
)
def test_valid_order_transitions_are_persisted(
    client, seed, current_status, next_status
):
    order = _order_with_status(seed, current_status)

    response = client.patch(
        f"/orders/{order['id']}/status",
        json={"status": next_status},
    )

    assert response.status_code == 200
    assert response.json()["status"] == next_status

    persisted = client.get(f"/orders/{order['id']}")
    assert persisted.status_code == 200
    assert persisted.json()["status"] == next_status


def test_skipping_order_status_returns_exact_conflict(client, seed):
    order = _order_with_status(seed, "placed")

    response = client.patch(
        f"/orders/{order['id']}/status",
        json={"status": "delivered"},
    )

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Cannot change status from 'placed' to 'delivered'"
    )


@pytest.mark.parametrize(
    ("current_status", "requested_status"),
    [
        ("shipped", "placed"),
        ("placed", "placed"),
        ("refunded", "placed"),
    ],
)
def test_disallowed_order_transitions_return_conflict(
    client, seed, current_status, requested_status
):
    order = _order_with_status(seed, current_status)

    response = client.patch(
        f"/orders/{order['id']}/status",
        json={"status": requested_status},
    )

    assert response.status_code == 409


def test_unknown_order_status_returns_422(client, seed):
    order = seed["orders"][0]

    response = client.patch(
        f"/orders/{order['id']}/status",
        json={"status": "unknown"},
    )

    assert response.status_code == 422


def test_updating_unknown_order_returns_404(client, seed):
    response = client.patch(
        f"/orders/{_unknown_order_id(seed)}/status",
        json={"status": "shipped"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Order not found"
