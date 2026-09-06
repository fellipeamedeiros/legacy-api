"""MCP (Model Context Protocol) server for the customer management system.

Exposes the business rules from ``app.services`` as tools that can be
consumed by AI agents through the MCP protocol. This is the system's
"interface" layer: it doesn't implement any business rule, it just
translates MCP calls into calls to ``CustomerService``.
"""

from __future__ import annotations

import os

from mcp.server.fastmcp import FastMCP

from app.models import CustomerStatus
from app.repository import CustomerNotFoundError, InMemoryCustomerRepository
from app.services import CustomerService, InvalidDiscountError

# Transport used by the server: "stdio" (default, for local use with MCP
# clients such as Claude Desktop/Devin) or "streamable-http" (for running
# as an HTTP service, e.g. Cloud Run). Controlled via an env var so the
# same code works in both scenarios.
_TRANSPORT = os.getenv("MCP_TRANSPORT", "stdio")
_PORT = int(os.getenv("PORT", "8080"))

mcp = FastMCP("legacy-api-customers", host="0.0.0.0", port=_PORT)

_repository = InMemoryCustomerRepository()
_service = CustomerService(_repository)


@mcp.tool()
def get_customer_status(customer_id: int) -> str:
    """Finds a customer by id and returns its status report,
    including the balance corrected for late-payment interest when applicable.
    """
    try:
        result = _service.get_customer_status(customer_id)
    except CustomerNotFoundError as exc:
        return str(exc)
    return result.report


@mcp.tool()
def get_general_report(status_filter: str | None = None) -> str:
    """Generates a consolidated report of all customers.

    Args:
        status_filter: Filters customers by the given status
            ("ACTIVE", "DELINQUENT" or "SUSPENDED"). If omitted, returns
            all customers.
    """
    status = None
    if status_filter is not None:
        try:
            status = CustomerStatus(status_filter.upper())
        except ValueError:
            valid_values = ", ".join(s.value for s in CustomerStatus)
            return f"Status '{status_filter}' is invalid. Accepted values: {valid_values}."

    summary = _service.generate_general_report(status_filter=status)
    return summary.report


@mcp.tool()
def apply_discount(customer_id: int, percentage: float) -> str:
    """Applies a discount percentage (e.g. 0.10 for 10%) to a customer's balance."""
    try:
        updated_customer = _service.apply_discount(customer_id, percentage)
    except CustomerNotFoundError as exc:
        return str(exc)
    except InvalidDiscountError as exc:
        return str(exc)
    return f"Discount applied. New balance for customer {updated_customer.id}: R${updated_customer.balance:.2f}"


if __name__ == "__main__":
    mcp.run(transport=_TRANSPORT)
