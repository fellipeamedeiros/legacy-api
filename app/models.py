"""Domain entities of the customer management system."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class CustomerStatus(str, Enum):
    """Possible statuses of a customer."""

    ACTIVE = "ACTIVE"
    DELINQUENT = "DELINQUENT"
    SUSPENDED = "SUSPENDED"


class CustomerPlan(str, Enum):
    """Plans available to a customer."""

    BASIC = "BASIC"
    PRO = "PRO"
    ENTERPRISE = "ENTERPRISE"


@dataclass(slots=True)
class Customer:
    """Represents a customer registered in the system."""

    id: int
    name: str
    status: CustomerStatus
    balance: float
    days_late: int
    plan: CustomerPlan

    def is_late(self) -> bool:
        """Indicates whether the customer has any registered days late."""
        return self.days_late > 0


@dataclass(slots=True, frozen=True)
class CustomerStatusResult:
    """Result of a customer status query, including the balance already
    corrected for interest and the formatted text report."""

    customer: Customer
    balance_with_interest: float
    report: str


@dataclass(slots=True, frozen=True)
class GeneralReportSummary:
    """Aggregated summary of a general customer report."""

    total_active: int
    total_delinquent: int
    total_suspended: int
    sum_balance_with_interest: float
    report: str
