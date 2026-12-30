"""HTTP client for the Acme Support Desk API."""

import os
from typing import Any

import httpx


API_URL = os.getenv("ACME_API_URL", "http://127.0.0.1:8000")

NEXT_ORDER_STATUS = {
    "placed": "shipped",
    "shipped": "delivered",
    "delivered": "returned",
    "returned": "refunded",
    "refunded": None,
}


class ApiError(Exception):
    """An error returned by the Acme API."""

    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)


class AcmeClient:
    """Call the Acme API from the Streamlit UI."""

    def __init__(self, http: httpx.Client | None = None) -> None:
        base_url = os.getenv("ACME_API_URL", API_URL)
        self.http = http or httpx.Client(base_url=base_url, timeout=10)

    @staticmethod
    def _params(**values: object) -> dict[str, object]:
        return {
            key: value
            for key, value in values.items()
            if value is not None and value != ""
        }

    def _request(self, method: str, url: str, **kwargs: object) -> Any:
        response = self.http.request(method, url, **kwargs)
        if response.is_success:
            return response.json()

        detail = ""
        try:
            body = response.json()
        except ValueError:
            detail = response.text or "Request failed"
        else:
            raw_detail = body.get("detail") if isinstance(body, dict) else body
            if isinstance(raw_detail, list):
                messages = []
                for error in raw_detail:
                    if not isinstance(error, dict):
                        messages.append(str(error))
                        continue
                    loc = error.get("loc", [])
                    field = str(loc[-1]) if loc else "request"
                    messages.append(f"{field}: {error.get('msg', 'Invalid value')}")
                detail = "; ".join(messages)
            elif raw_detail is not None:
                detail = str(raw_detail)
            else:
                detail = str(body)

        raise ApiError(response.status_code, detail)

    def health(self) -> dict:
        return self._request("GET", "/health")

    def list_customers(
        self,
        city: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict:
        params = self._params(city=city, page=page, page_size=page_size)
        return self._request("GET", "/customers", params=params)

    def get_customer(self, customer_id: int) -> dict:
        return self._request("GET", f"/customers/{customer_id}")

    def customer_orders(self, customer_id: int) -> list[dict]:
        return self._request("GET", f"/customers/{customer_id}/orders")

    def search_orders(
        self,
        status: str | None = None,
        customer_id: int | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict:
        params = self._params(
            status=status,
            customer_id=customer_id,
            date_from=date_from,
            date_to=date_to,
            page=page,
            page_size=page_size,
        )
        return self._request("GET", "/orders/search", params=params)

    def get_order(self, order_id: str) -> dict:
        return self._request("GET", f"/orders/{order_id}")

    def update_order_status(self, order_id: str, status: str) -> dict:
        return self._request(
            "PATCH",
            f"/orders/{order_id}/status",
            json={"status": status},
        )

    def list_tickets(
        self,
        status: str | None = None,
        priority: str | None = None,
        customer_id: int | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict:
        params = self._params(
            status=status,
            priority=priority,
            customer_id=customer_id,
            page=page,
            page_size=page_size,
        )
        return self._request("GET", "/tickets", params=params)

    def get_ticket(self, ticket_id: int) -> dict:
        return self._request("GET", f"/tickets/{ticket_id}")

    def create_ticket(
        self,
        payload: dict | None = None,
        **kwargs: object,
    ) -> dict:
        data = dict(payload or {})
        data.update(kwargs)
        return self._request("POST", "/tickets", json=data)

    def update_ticket_status(self, ticket_id: int, status: str) -> dict:
        return self._request(
            "PATCH",
            f"/tickets/{ticket_id}/status",
            json={"status": status},
        )

    def ticket_counts(self) -> dict[str, int]:
        counts = {}
        for status in ("open", "in_progress", "resolved", "closed"):
            page = self.list_tickets(status=status, page=1, page_size=1)
            counts[status] = page["total"]
        return counts
