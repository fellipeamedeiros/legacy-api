# legacy-api

> "If it works, don't touch it." — some programmer, somewhere, sometime.

This repository contains a customer management and reporting system, written in Python, used as a *vibecoding* demonstration: starting from bad (but functional) legacy code and, with the help of AI, evolving it into a modern, well-structured, and testable **MCP (Model Context Protocol) server**.

- **State A** — `legacy_system.py`: intentionally poorly written monolith (kept in the repository as a historical reference of the "before").
- **State B** — `app/` package: modernized version, exposed as an MCP server. This is what this README documents from here on.

## What the system does

The MCP server exposes three tools for customer management:

- `get_customer_status`: looks up a customer by id and returns its status report (with the balance corrected for late-payment interest, when applicable).
- `get_general_report`: generates a consolidated report of all customers, with optional filtering by status (`ACTIVE`, `DELINQUENT`, `SUSPENDED`).
- `apply_discount`: applies a percentage discount to a customer's balance, respecting a configurable maximum limit.

Customer data lives in an in-memory repository (`InMemoryCustomerRepository`), easily replaceable with a real database implementation.

## Project structure

```
legacy-api/
├── app/
│   ├── config.py        # configuration via environment variables (.env)
│   ├── models.py         # domain entities (Customer, CustomerStatus, ...)
│   ├── repository.py     # data access (contract + in-memory implementation)
│   ├── services.py       # business rules (interest, discount, reports)
│   └── mcp_server.py      # MCP server, exposes the business rules as tools
├── tests/
│   └── test_services.py  # unit tests for the business rules
├── legacy_system.py      # State A: original legacy code, kept as a reference
├── pyproject.toml
├── requirements.txt        # dependencies for building the Docker image
├── Dockerfile              # image for running as an HTTP service (Cloud Run)
└── .env.example
```

## How to run

Requires Python 3.11+.

```bash
pip install -e .
cp .env.example .env   # adjust the values as needed
```

### Run the MCP server (local, via stdio)

```bash
python -m app.mcp_server
```

By default the server uses the *stdio* transport, in the format expected by local MCP clients (e.g. Claude Desktop, Devin, or any client that implements the protocol). To connect a local MCP client, configure it to run `python -m app.mcp_server` in this directory.

### Run as an HTTP service (Docker / Cloud Run)

To expose the server as an HTTP service (required in environments such as Cloud Run), set `MCP_TRANSPORT=streamable-http`:

```bash
docker build -t legacy-api-mcp .
docker run -p 8080:8080 legacy-api-mcp
```

The MCP endpoint is available at `POST http://localhost:8080/mcp`. The port is read from the `PORT` environment variable (default `8080`), compatible with Cloud Run's contract.

To deploy to Cloud Run:

```bash
gcloud run deploy legacy-api-mcp \
  --source . \
  --region <your-region> \
  --allow-unauthenticated \
  --set-env-vars MCP_TRANSPORT=streamable-http
```

Adjust `--allow-unauthenticated` and the other environment variables (`LEGACY_API_*`) according to your environment's security policy.

### Run the tests

```bash
pip install -e ".[dev]"
pytest
```

## Configuration

All sensitive or environment-specific values are read from environment variables (prefix `LEGACY_API_`), never hardcoded in the code. See `.env.example` for the full list (API key, admin credentials, discount limit, interest rate, etc.).

## From legacy to modernization

The `legacy_system.py` file (State A) intentionally contains a series of bad practices — monolithic architecture, global state, hardcoded values, no type hints/docstrings, generic exception handling, and tightly coupled logic. The `app/` package (State B) addresses each of these points:

| Legacy problem | Modernization solution |
| --- | --- |
| Everything in a single file | Separate layers: `models`, `config`, `repository`, `services`, `mcp_server` |
| Global state (`cache_customers`, `call_counter`) | State encapsulated in instances (repository, service) |
| Hardcoded values (keys, credentials, URLs) | Configuration via `pydantic-settings` and environment variables |
| No type hints / docstrings | Full typing and docstrings on all public functions |
| `except Exception: pass` | Specific domain exceptions (`CustomerNotFoundError`, `InvalidDiscountError`) |
| Coupled logic, hard to test | Business rules isolated in `services.py`, with 13 unit tests covering the main scenarios |
| Prints as a form of "logging" | Python's standard `logging` |
| No interface for AI agents | Exposed via an MCP server (`FastMCP`), with typed and documented tools |

## Disclaimer

Credentials, API keys, and URLs present in this repository (including in the legacy code) are **fictitious**, created solely for demonstration purposes. Do not do this in production. Ever.
