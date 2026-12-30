"""Streamlit UI for the Acme Support Desk."""

from collections.abc import Callable
import os
from typing import TypeVar

import httpx
import pandas as pd
import streamlit as st

try:
    from ui.api_client import API_URL, AcmeClient, ApiError, NEXT_ORDER_STATUS
except ModuleNotFoundError as exc:
    if exc.name != "ui":
        raise
    from api_client import API_URL, AcmeClient, ApiError, NEXT_ORDER_STATUS


T = TypeVar("T")

st.set_page_config(page_title="Acme Support Desk", page_icon="AC", layout="wide")


def call_api(action: Callable[[], T]) -> T | None:
    """Call the API and display one consistent UI error."""
    try:
        return action()
    except ApiError as exc:
        st.error(f"{exc.status_code} — {exc.detail}")
    except httpx.RequestError:
        st.error(
            f"Cannot reach the API at {os.getenv('ACME_API_URL', API_URL)}. "
            "Start it with uvicorn app.main:app --reload"
        )
        st.stop()
    return None


def show_success() -> None:
    """Show and clear a success message saved before a rerun."""
    message = st.session_state.pop("ui_success", None)
    if message:
        st.success(message)


def pagination(page: int, page_size: int, total: int) -> None:
    """Show standard pagination details."""
    st.caption(f"{total} result(s)")


client = AcmeClient()


def dashboard_page() -> None:
    st.header("Dashboard")

    counts = call_api(client.ticket_counts)
    if counts is not None:
        columns = st.columns(4)
        for column, status in zip(
            columns, ("open", "in_progress", "resolved", "closed"), strict=True
        ):
            column.metric(status.replace("_", " ").title(), counts[status])

    tickets = call_api(
        lambda: client.list_tickets(
            status="open",
            priority="high",
            page=1,
            page_size=10,
        )
    )
    if tickets is not None:
        st.subheader("10 newest open high-priority tickets")
        st.dataframe(pd.DataFrame(tickets["items"]), hide_index=True, width="stretch")


def customers_page() -> None:
    st.header("Customers")
    show_success()

    city = st.text_input("City")
    page = st.number_input("Page", min_value=1, value=1, step=1)
    page_size = st.selectbox("Page size", (10, 20, 50, 100), index=1)

    result = call_api(
        lambda: client.list_customers(
            city=city or None,
            page=int(page),
            page_size=int(page_size),
        )
    )
    if result is not None:
        pagination(int(page), int(page_size), result["total"])
        st.dataframe(pd.DataFrame(result["items"]), hide_index=True, width="stretch")

    st.subheader("Customer details")
    customer_id = st.number_input("Customer ID", min_value=1, value=1, step=1)
    if st.button("View customer"):
        customer = call_api(lambda: client.get_customer(int(customer_id)))
        if customer is not None:
            st.dataframe(pd.DataFrame([customer]), hide_index=True, width="stretch")
            orders = call_api(lambda: client.customer_orders(int(customer_id)))
            if orders is not None:
                st.subheader("Customer orders")
                st.dataframe(
                    pd.DataFrame(orders),
                    hide_index=True,
                    width="stretch",
                )


def orders_page() -> None:
    st.header("Orders")
    show_success()

    status = st.selectbox(
        "Status",
        ("All", "placed", "shipped", "delivered", "returned", "refunded"),
    )
    customer_id = st.text_input("Customer ID")
    date_from = st.date_input("Date from", value=None)
    date_to = st.date_input("Date to", value=None)
    page = st.number_input("Page", min_value=1, value=1, step=1)
    page_size = st.selectbox("Page size", (10, 20, 50, 100), index=1)

    customer_id_valid = True
    try:
        customer_id_value = int(customer_id) if customer_id else None
    except ValueError:
        st.error("Customer ID must be a number")
        customer_id_valid = False

    result = (
        call_api(
            lambda: client.search_orders(
                status=None if status == "All" else status,
                customer_id=customer_id_value,
                date_from=date_from.isoformat() if date_from else None,
                date_to=date_to.isoformat() if date_to else None,
                page=int(page),
                page_size=int(page_size),
            )
        )
        if customer_id_valid
        else None
    )
    if result is not None:
        pagination(int(page), int(page_size), result["total"])
        st.dataframe(pd.DataFrame(result["items"]), hide_index=True, width="stretch")

    st.subheader("Order details")
    order_id = st.text_input("Order ID")
    if st.button("View order"):
        st.session_state["selected_order_id"] = order_id or None

    selected_order_id = st.session_state.get("selected_order_id")
    if selected_order_id:
        order = call_api(lambda: client.get_order(selected_order_id))
        if order is not None:
            st.dataframe(pd.DataFrame([order]), hide_index=True, width="stretch")
            next_status = NEXT_ORDER_STATUS[order["status"]]
            if next_status is not None:
                if st.button(
                    f"Move to {next_status}",
                    key=f"move_{selected_order_id}",
                ):
                    changed = call_api(
                        lambda: client.update_order_status(
                            selected_order_id,
                            next_status,
                        )
                    )
                    if changed is not None:
                        st.session_state["ui_success"] = (
                            f"Order {selected_order_id} moved to {next_status}"
                        )
                        st.rerun()


def tickets_page() -> None:
    st.header("Tickets")
    show_success()

    queue_tab, details_tab, raise_tab = st.tabs(
        ("Queue", "Ticket details", "Raise a ticket")
    )

    with queue_tab:
        status = st.selectbox(
            "Status",
            ("All", "open", "in_progress", "resolved", "closed"),
        )
        priority = st.selectbox(
            "Priority",
            ("All", "low", "medium", "high"),
        )
        customer_id = st.text_input("Customer ID")
        page = st.number_input("Page", min_value=1, value=1, step=1)
        page_size = st.selectbox("Page size", (10, 20, 50, 100), index=1)

        customer_id_valid = True
        try:
            customer_id_value = int(customer_id) if customer_id else None
        except ValueError:
            st.error("Customer ID must be a number")
            customer_id_valid = False

        result = (
            call_api(
                lambda: client.list_tickets(
                    status=None if status == "All" else status,
                    priority=None if priority == "All" else priority,
                    customer_id=customer_id_value,
                    page=int(page),
                    page_size=int(page_size),
                )
            )
            if customer_id_valid
            else None
        )
        if result is not None:
            pagination(int(page), int(page_size), result["total"])
            st.dataframe(
                pd.DataFrame(result["items"]),
                hide_index=True,
                width="stretch",
            )

    with details_tab:
        ticket_id = st.number_input("Ticket ID", min_value=1, value=1, step=1)
        if st.button("View ticket"):
            st.session_state["selected_ticket_id"] = int(ticket_id)

        selected_ticket_id = st.session_state.get("selected_ticket_id")
        if selected_ticket_id is not None:
            ticket = call_api(lambda: client.get_ticket(selected_ticket_id))
            if ticket is not None:
                st.dataframe(
                    pd.DataFrame([ticket]),
                    hide_index=True,
                    width="stretch",
                )
                if ticket["status"] != "closed":
                    new_status = st.selectbox(
                        "New status",
                        ("open", "in_progress", "resolved", "closed"),
                        key=f"ticket_status_{selected_ticket_id}",
                    )
                    if st.button(
                        "Change status",
                        key=f"change_{selected_ticket_id}",
                    ):
                        changed = call_api(
                            lambda: client.update_ticket_status(
                                selected_ticket_id,
                                new_status,
                            )
                        )
                        if changed is not None:
                            st.session_state["ui_success"] = (
                                f"Ticket {selected_ticket_id} changed to {new_status}"
                            )
                            st.rerun()

    with raise_tab:
        with st.form("raise_ticket"):
            customer_id = st.number_input(
                "Customer ID",
                min_value=1,
                value=1,
                step=1,
            )
            order_id = st.text_input("Order ID")
            subject = st.text_input("Subject")
            message = st.text_area("Message")
            channel = st.selectbox(
                "Channel",
                ("email", "chat", "whatsapp", "phone"),
            )
            priority = st.selectbox(
                "Priority",
                ("low", "medium", "high"),
                index=1,
            )
            submitted = st.form_submit_button("Raise ticket")

        if submitted:
            payload = {
                "customer_id": int(customer_id),
                "subject": subject,
                "message": message,
                "channel": channel,
                "priority": priority,
            }
            if order_id:
                payload["order_id"] = order_id

            ticket = call_api(lambda: client.create_ticket(payload))
            if ticket is not None:
                st.session_state["ui_success"] = (
                    f"Ticket {ticket['id']} raised successfully"
                )
                st.rerun()


pages: dict[str, Callable[[], None]] = {
    "Dashboard": dashboard_page,
    "Customers": customers_page,
    "Orders": orders_page,
    "Tickets": tickets_page,
}

st.sidebar.title("Acme Support Desk")
selected = st.sidebar.radio("Navigation", list(pages))
pages[selected]()
