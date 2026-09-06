"""Business rules for customer management.

This layer knows nothing about data access details (it only uses the
``CustomerRepository`` contract) nor transport/presentation details
(MCP, HTTP, CLI); it only implements the business rules and formats text
reports, which makes it easy to test in isolation.
"""

from __future__ import annotations

import logging
from datetime import datetime

from app.config import settings
from app.models import Customer, CustomerStatus, CustomerStatusResult, GeneralReportSummary
from app.repository import CustomerRepository

logger = logging.getLogger(__name__)


class InvalidDiscountError(Exception):
    """Raised when a discount percentage outside the allowed range is requested."""


def calculate_balance_with_interest(customer: Customer, daily_interest_rate: float | None = None) -> float:
    """Calculates the customer's balance applying interest proportional to the days late."""
    if not customer.is_late():
        return customer.balance

    rate = daily_interest_rate if daily_interest_rate is not None else settings.late_interest_rate
    return round(customer.balance - (customer.balance * rate * customer.days_late), 2)


def build_customer_report(customer: Customer, balance_with_interest: float) -> str:
    """Formats the text report for a single customer."""
    status_messages = {
        CustomerStatus.DELINQUENT: "Delinquent customer. A collection action is recommended.",
        CustomerStatus.SUSPENDED: "Suspended customer.",
        CustomerStatus.ACTIVE: "Customer in good standing.",
    }

    lines = [
        "-" * 40,
        f"CUSTOMER REPORT #{customer.id}",
        f"Name: {customer.name}",
        f"Status: {customer.status.value}",
        f"Plan: {customer.plan.value}",
        f"Gross balance: R${customer.balance:.2f}",
        f"Days late: {customer.days_late}",
        f"Balance with interest: R${balance_with_interest:.2f}",
        f">>> {status_messages[customer.status]}",
        "-" * 40,
    ]
    return "\n".join(lines)


class CustomerService:
    """Application service for customer queries and management."""

    def __init__(self, repository: CustomerRepository) -> None:
        self._repository = repository

    def get_customer_status(self, customer_id: int) -> CustomerStatusResult:
        """Finds a customer and returns its consolidated status, including
        the balance corrected for interest and the formatted text report."""
        customer = self._repository.find_by_id(customer_id)
        balance_with_interest = calculate_balance_with_interest(customer)
        report = build_customer_report(customer, balance_with_interest)
        logger.info("Status queried for customer id=%s status=%s", customer.id, customer.status.value)
        return CustomerStatusResult(customer=customer, balance_with_interest=balance_with_interest, report=report)

    def generate_general_report(self, status_filter: CustomerStatus | None = None) -> GeneralReportSummary:
        """Generates a consolidated report of all customers, with an
        optional status filter."""
        customers = self._repository.list_all()
        if status_filter is not None:
            customers = [c for c in customers if c.status == status_filter]

        report_blocks = [f"GENERAL REPORT - {datetime.now().isoformat()}"]
        total_active = total_delinquent = total_suspended = 0
        balance_sum = 0.0

        for customer in customers:
            result = self.get_customer_status(customer.id)
            report_blocks.append(result.report)

            if customer.status is CustomerStatus.ACTIVE:
                total_active += 1
            elif customer.status is CustomerStatus.DELINQUENT:
                total_delinquent += 1
            elif customer.status is CustomerStatus.SUSPENDED:
                total_suspended += 1

            balance_sum += result.balance_with_interest

        balance_sum = round(balance_sum, 2)
        report_blocks.append(
            "\n".join(
                [
                    "===== GENERAL SUMMARY =====",
                    f"Total active: {total_active}",
                    f"Total delinquent: {total_delinquent}",
                    f"Total suspended: {total_suspended}",
                    f"Sum of balance (with interest): R${balance_sum:.2f}",
                ]
            )
        )

        return GeneralReportSummary(
            total_active=total_active,
            total_delinquent=total_delinquent,
            total_suspended=total_suspended,
            sum_balance_with_interest=balance_sum,
            report="\n\n".join(report_blocks),
        )

    def apply_discount(self, customer_id: int, percentage: float) -> Customer:
        """Applies a discount percentage to a customer's balance.

        Raises ``InvalidDiscountError`` if the percentage is outside the
        allowed range (0 to ``settings.discount_limit``).
        """
        if not 0 <= percentage <= settings.discount_limit:
            raise InvalidDiscountError(
                f"Discount percentage {percentage:.2%} outside the allowed limit "
                f"(0% to {settings.discount_limit:.0%})."
            )

        customer = self._repository.find_by_id(customer_id)
        new_balance = round(customer.balance - (customer.balance * percentage), 2)
        updated_customer = Customer(
            id=customer.id,
            name=customer.name,
            status=customer.status,
            balance=new_balance,
            days_late=customer.days_late,
            plan=customer.plan,
        )
        self._repository.save(updated_customer)
        logger.info("Discount of %.2f%% applied to customer id=%s", percentage * 100, customer_id)
        return updated_customer
