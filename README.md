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

## Deploy on Render

Push the repository to GitHub, then create two Render services from the same repository and branch, in the same region:

1. Create a **Private Service** for the API. Use `pip install -r requirements.txt` as the build command and `uvicorn app.main:app --host 0.0.0.0 --port 10000` as the start command.
2. Attach a persistent disk to the API service with mount path `/var/data`, then set `ACME_DATABASE_URL` to `sqlite:////var/data/acme.db`. The API uses this setting instead of the local project-root database path.
3. Create a **Web Service** for the UI. Use `pip install -r requirements.txt` as the build command and `streamlit run ui/streamlit_app.py --server.address 0.0.0.0 --server.port $PORT --server.headless true` as the start command.
4. In the UI service's environment settings, set `ACME_API_URL` to the API service's internal address from Render's **Connect** page, including the `http://` scheme and port (for example, `http://acme-api:10000`). Keep both services in the same region.
5. Open the UI service's public `onrender.com` URL.

Render's default filesystem is ephemeral; its persistent disks are available on paid services. Keep the API at one instance because this SQLite database file is local to that service. The API is private so only services on the same Render private network can call it. This is important because the API currently has no authentication. See Render's [persistent disk](https://render.com/docs/disks), [private service](https://render.com/docs/private-services), and [private network](https://render.com/docs/private-network) documentation.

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


# TO run application

# Since this environment was successfully synced with Python 3.14, try in Command Prompt:
  # uv run --python 3.14 streamlit run ui\streamlit_app.py
# Start the API with the same Python version in your other terminal:
  # uv run --python 3.14 uvicorn app.main:app --reload