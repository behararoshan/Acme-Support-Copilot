"""Tests for order search."""

from datetime import datetime, time


def _date(order):
    return datetime.fromisoformat(order["created_at"]).date()


def test_search_orders_without_filters_returns_all_orders(client):
    response = client.get("/orders/search")

    assert response.status_code == 200
    assert response.json()["total"] == 1000


def test_search_orders_filters_by_status(client, seed):
    status = seed["orders"][0]["status"]
    expected = [order for order in seed["orders"] if order["status"] == status]

    response = client.get("/orders/search", params={"status": status})

    assert response.status_code == 200
    assert response.json()["total"] == len(expected)


def test_search_orders_filters_by_customer_id(client, seed):
    customer_id = seed["orders"][0]["customer_id"]
    expected = [
        order for order in seed["orders"] if order["customer_id"] == customer_id
    ]

    response = client.get("/orders/search", params={"customer_id": customer_id})

    assert response.status_code == 200
    assert response.json()["total"] == len(expected)


def test_search_orders_filters_by_date_from(client, seed):
    date_from = _date(seed["orders"][0])
    expected = [order for order in seed["orders"] if _date(order) >= date_from]

    response = client.get("/orders/search", params={"date_from": date_from.isoformat()})

    assert response.status_code == 200
    assert response.json()["total"] == len(expected)


def test_search_orders_filters_by_date_to(client, seed):
    date_to = _date(seed["orders"][0])
    expected = [order for order in seed["orders"] if _date(order) <= date_to]

    response = client.get("/orders/search", params={"date_to": date_to.isoformat()})

    assert response.status_code == 200
    assert response.json()["total"] == len(expected)


def test_search_orders_combines_all_filters(client, seed):
    order = seed["orders"][0]
    order_date = _date(order)
    expected = [
        candidate
        for candidate in seed["orders"]
        if candidate["status"] == order["status"]
        and candidate["customer_id"] == order["customer_id"]
        and _date(candidate) >= order_date
        and _date(candidate) <= order_date
    ]

    response = client.get(
        "/orders/search",
        params={
            "status": order["status"],
            "customer_id": order["customer_id"],
            "date_from": order_date.isoformat(),
            "date_to": order_date.isoformat(),
        },
    )

    assert response.status_code == 200
    assert response.json()["total"] == len(expected)


def test_search_orders_date_to_includes_the_entire_day(client, seed):
    order = next(
        order
        for order in seed["orders"]
        if datetime.fromisoformat(order["created_at"]).time() > time.min
    )
    order_date = _date(order)
    expected = [
        candidate for candidate in seed["orders"] if _date(candidate) == order_date
    ]

    response = client.get(
        "/orders/search",
        params={
            "date_from": order_date.isoformat(),
            "date_to": order_date.isoformat(),
            "page_size": 100,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == len(expected)
    assert {item["id"] for item in body["items"]} == {
        candidate["id"] for candidate in expected
    }


def test_search_orders_rejects_reversed_date_range(client):
    response = client.get(
        "/orders/search",
        params={"date_from": "2026-03-02", "date_to": "2026-03-01"},
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "date_from must be on or before date_to"


def test_search_orders_rejects_invalid_status(client):
    response = client.get("/orders/search", params={"status": "unknown"})

    assert response.status_code == 422


def test_search_orders_rejects_malformed_date(client):
    response = client.get("/orders/search", params={"date_from": "not-a-date"})

    assert response.status_code == 422


def test_search_orders_are_newest_first(client, seed):
    expected = sorted(
        seed["orders"],
        key=lambda order: (
            datetime.fromisoformat(order["created_at"]),
            order["id"],
        ),
        reverse=True,
    )

    response = client.get("/orders/search", params={"page_size": 100})

    assert response.status_code == 200
    assert [order["id"] for order in response.json()["items"]] == [
        order["id"] for order in expected[:100]
    ]


def test_search_orders_last_page_and_page_past_end(client):
    last_page = client.get(
        "/orders/search",
        params={"page": 10, "page_size": 100},
    )
    past_end = client.get(
        "/orders/search",
        params={"page": 11, "page_size": 100},
    )

    assert last_page.status_code == 200
    assert len(last_page.json()["items"]) == 100
    assert past_end.status_code == 200
    assert past_end.json()["items"] == []
    assert past_end.json()["total"] == last_page.json()["total"] == 1000


def test_get_order_still_resolves_dynamic_route(client, seed):
    expected = next(order for order in seed["orders"] if order["id"] == "A-1001")

    response = client.get("/orders/A-1001")

    assert response.status_code == 200
    assert response.json()["id"] == expected["id"]
