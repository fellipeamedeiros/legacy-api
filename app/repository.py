"""Data access layer.

Defines a contract (``CustomerRepository``) for accessing customer data
and an in-memory implementation (``InMemoryCustomerRepository``), used as
a stand-in for a real database. Swapping the data source (e.g. for
SQLite, PostgreSQL, etc.) just means creating a new implementation of the
protocol, without touching the service layer.
"""

from __future__ import annotations

from typing import Protocol

from app.models import Customer, CustomerPlan, CustomerStatus


class CustomerNotFoundError(Exception):
    """Raised when a customer is not found in the repository."""

    def __init__(self, customer_id: int) -> None:
        self.customer_id = customer_id
        super().__init__(f"Customer with id={customer_id} not found.")


class CustomerRepository(Protocol):
    """Contract for accessing customer data."""

    def find_by_id(self, customer_id: int) -> Customer:
        """Finds a customer by id. Raises ``CustomerNotFoundError`` if it doesn't exist."""
        ...

    def list_all(self) -> list[Customer]:
        """Returns all registered customers."""
        ...

    def save(self, customer: Customer) -> None:
        """Persists the changes made to a customer."""
        ...


class InMemoryCustomerRepository:
    """In-memory implementation of ``CustomerRepository``, used for
    development and testing. Replaces the legacy script's global ``d1``
    dictionary with an encapsulated, testable structure.
    """

    def __init__(self) -> None:
        self._customers: dict[int, Customer] = {
            1: Customer(1, "Joao da Silva", CustomerStatus.ACTIVE, 1500.75, 0, CustomerPlan.PRO),
            2: Customer(2, "Maria Oliveira", CustomerStatus.DELINQUENT, -320.50, 45, CustomerPlan.BASIC),
            3: Customer(3, "Empresa XPTO LTDA", CustomerStatus.ACTIVE, 9999.99, 0, CustomerPlan.ENTERPRISE),
            4: Customer(4, "Carlos Pereira", CustomerStatus.SUSPENDED, 0.0, 12, CustomerPlan.BASIC),
        }

    def find_by_id(self, customer_id: int) -> Customer:
        customer = self._customers.get(customer_id)
        if customer is None:
            raise CustomerNotFoundError(customer_id)
        return customer

    def list_all(self) -> list[Customer]:
        return list(self._customers.values())

    def save(self, customer: Customer) -> None:
        self._customers[customer.id] = customer
