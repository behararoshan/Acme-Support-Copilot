# Acme Support Copilot

Acme Support Copilot is a support desk for looking up customers and orders, moving orders through their lifecycle, and working support tickets. It provides a FastAPI backend and a Streamlit interface backed by SQLite, with seed data for a ready-to-run demonstration.

**Architecture:** Streamlit → FastAPI → SQLite

## Run the application

Use Python 3.12 or later. Install the project and its development tools:

```powershell
uv sync --all-groups
```

Start the API in one terminal from the project root:

```powershell
uv run uvicorn app.main:app --reload
```

The API is available at <http://127.0.0.1:8000>; interactive API documentation is at <http://127.0.0.1:8000/docs>.

Start the UI in a second terminal from the project root:

```powershell
uv run streamlit run ui/streamlit_app.py
```

Open the local URL printed by Streamlit (usually <http://localhost:8501>). The UI reads `ACME_API_URL`; it defaults to `http://127.0.0.1:8000`. Set it only when the API is at another address:

```powershell
$env:ACME_API_URL = "http://127.0.0.1:8000"
```

In Command Prompt, the equivalent is:

```cmd
set "ACME_API_URL=http://127.0.0.1:8000"
```

## Test and lint

```powershell
uv run pytest -q
uv run ruff check .
```

## Data

`data/seed.json` provides 200 customers, 1,000 orders, and 300 tickets. The API loads it into `acme.db` on startup when the customers table is empty. **Do not edit `data/seed.json` or `scripts/generate_seed.py`.**

## Endpoints

| Use case | Method | Path | Description |
|---|---|---|---|
| UC1 | GET | `/health` | Health check |
| UC2 | GET | `/customers` | Filter customers by city; paginated |
| UC3 | GET | `/customers/{customer_id}` | Customer details |
| UC4 | GET | `/customers/{customer_id}/orders` | Customer order history, newest first |
| UC5 | GET | `/orders` | All orders, newest first; paginated |
| UC6 | GET | `/orders/search` | Search by status, customer, and inclusive date range; paginated |
| UC7 | GET | `/orders/{order_id}` | Order details |
| UC8 | PATCH | `/orders/{order_id}/status` | Move an order forward one status |
| UC9 | POST | `/tickets` | Raise a ticket |
| UC10 | GET | `/tickets` | Filter tickets by status, priority, and customer; paginated |
| UC11 | GET | `/tickets/{ticket_id}` | Ticket details |
| UC12 | PATCH | `/tickets/{ticket_id}/status` | Change a ticket status |

Paginated endpoints accept `page` (default `1`, minimum `1`) and `page_size` (default `20`, range `1`–`100`). Their response has this shape:

```json
{
  "items": [],
  "total": 0,
  "page": 1,
  "page_size": 20
}
```

## Project layout

```text
app/                 FastAPI app, database, models, schemas, seed loader, and routes
  api/               Customer, order, ticket, and pagination endpoints
data/                Provided seed data (do not edit)
scripts/             Seed data generator (do not edit)
specs/               Backend and UI specification
src/                 Python package entry point
tests/               API, seed, and UI client tests
ui/                  Streamlit app and HTTP API client
README.md
pyproject.toml
requirements.txt
uv.lock
```
