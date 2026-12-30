"""Tests for customer endpoints."""

from datetime import datetime

import pytest


def test_list_customers_default_paging(client):
    response = client.get("/customers")

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"items", "total", "page", "page_size"}
    assert len(body["items"]) == 20
    assert body["total"] == 200
    assert body["page"] == 1
    assert body["page_size"] == 20


@pytest.mark.parametrize(
    ("params", "invalid_value"),
    [
        ({"page_size": 101}, "page_size"),
        ({"page_size": 0}, "page_size"),
        ({"page": 0}, "page"),
    ],
)
def test_list_customers_rejects_invalid_paging(client, params, invalid_value):
    response = client.get("/customers", params=params)

    assert response.status_code == 422
    assert any(
        error["loc"][-1] == invalid_value for error in response.json()["detail"]
    )


def test_list_customers_filters_by_city(client, seed):
    city = seed["customers"][0]["city"]
    expected_count = sum(customer["city"] == city for customer in seed["customers"])

    response = client.get("/customers", params={"city": city, "page_size": 100})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == expected_count
    assert all(customer["city"] == city for customer in body["items"])


def test_get_customer(client, seed):
    expected = seed["customers"][0]

    response = client.get(f"/customers/{expected['id']}")

    assert response.status_code == 200
    assert response.json()["id"] == expected["id"]
    assert response.json()["email"] == expected["email"]


def test_get_unknown_customer_returns_404(client, seed):
    customer_id = max(customer["id"] for customer in seed["customers"]) + 1

    response = client.get(f"/customers/{customer_id}")

    assert response.status_code == 404
    assert response.json()["detail"] == "Customer not found"


def test_customer_orders_are_newest_first_and_belong_to_customer(client, seed):
    customer_id = seed["orders"][0]["customer_id"]
    expected_orders = [
        order for order in seed["orders"] if order["customer_id"] == customer_id
    ]
    expected_orders.sort(
        key=lambda order: (datetime.fromisoformat(order["created_at"]), order["id"]),
        reverse=True,
    )

    response = client.get(f"/customers/{customer_id}/orders")

    assert response.status_code == 200
    orders = response.json()
    assert all(order["customer_id"] == customer_id for order in orders)
    assert [order["id"] for order in orders] == [
        order["id"] for order in expected_orders
    ]


def test_customer_orders_for_unknown_customer_returns_404(client, seed):
    customer_id = max(customer["id"] for customer in seed["customers"]) + 1

    response = client.get(f"/customers/{customer_id}/orders")

    assert response.status_code == 404
    assert response.json()["detail"] == "Customer not found"
