# legacy-api

> "If it works, don't touch it." — some programmer, somewhere, sometime.

This repository contains an **intentionally legacy** customer management and reporting system written in Python. It serves as **"State A"** for a *vibecoding* demonstration: using AI to refactor bad (but functional) code into a modern, well-structured, and testable **MCP (Model Context Protocol) server** — "State B".

In other words: this is **not** an example of best practices. It is the exact opposite, by design.

## What the system does

It simulates a small internal customer management system:

- Fetches customer data and generates a "status report" (including a late-payment interest calculation).
- Generates a general report of all customers, with status-based filtering.
- Applies a discount to a customer's balance.
- Performs an administrator "login" (please do not use this as a security reference).

Customer data is stored in an in-memory dictionary (`d1`), simulating a database.

## Project structure

```
legacy-api/
└── legacy_system.py   # everything. literally everything is here.
```

Yes, it's a single file. Yes, that's intentional.

## How to run

Requires only Python 3 (no external dependencies).

```bash
python legacy_system.py
```

By default, all output is printed in English. To get the same output in Portuguese,
set the `APP_LANG` environment variable to `pt` before running:

```bash
APP_LANG=pt python legacy_system.py
```

Any other value (or no value at all) falls back to English.

This will:

1. Log in as admin.
2. Fetch and print a report for a few customers.
3. Apply a test discount.
4. Generate general reports (with and without status filtering).
5. Print a bunch of stuff to the terminal, because that's how this system "logs."

## Intentionally included "technical debt"

This code was written to serve as educational material for refactoring. It intentionally contains:

- **Monolithic architecture**: a single file with no separation of layers (no MVC, repositories, or services).
- **Mixed responsibilities**: data access, business logic, string formatting, and log printing all within the same functions.
- **Global state**: `cache_clientes`, `contador_chamadas`, `ultimo_erro`.
- **Poor naming**: `d1`, `temp_var`, `x`, `k`.
- **Hardcoded values**: connection string, API key, admin username/password, external service URL.
- **No type hints or docstrings** anywhere.
- **Generic exception handling** (`except Exception: pass`), silently masking errors.
- **Tightly coupled logic** that is difficult to test in isolation—the general report function calls the individual status function within a loop, mixing side effects with calculations.

**Do not use this code as a reference for how to write software.** It exists to be refactored.

## Demonstration Objective

The goal is to use this repository as a starting point to evolve the code—with the help of AI—towards:

- Clear separation of concerns (data, domain, and presentation layers).
- Removal of global state and hardcoded values ​​(using environment variables/configuration).
- Static typing and docstrings.
- Specific and meaningful exception handling.
- Exposing functionalities as tools for an **MCP server**, enabling AI agents to query clients and generate reports in a standardized way.

## Disclaimer

Credentials, API keys, and URLs found in this code are **fictitious** and created solely for demonstration purposes. Do not do this in production. Ever.
