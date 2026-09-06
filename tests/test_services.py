"""Unit tests for the business rules in ``app.services``."""

from __future__ import annotations

import pytest

from app.models import Customer, CustomerPlan, CustomerStatus
from app.repository import CustomerNotFoundError, InMemoryCustomerRepository
from app.services import (
    CustomerService,
    InvalidDiscountError,
    build_customer_report,
    calculate_balance_with_interest,
)


@pytest.fixture
def repository() -> InMemoryCustomerRepository:
    return InMemoryCustomerRepository()


@pytest.fixture
def service(repository: InMemoryCustomerRepository) -> CustomerService:
    return CustomerService(repository)


class TestCalculateBalanceWithInterest:
    def test_without_late_days_returns_original_balance(self) -> None:
        customer = Customer(1, "Fulano", CustomerStatus.ACTIVE, 1000.0, 0, CustomerPlan.PRO)
        assert calculate_balance_with_interest(customer) == 1000.0

    def test_with_late_days_applies_proportional_interest(self) -> None:
        customer = Customer(1, "Fulano", CustomerStatus.DELINQUENT, 1000.0, 10, CustomerPlan.BASIC)
        # 1000 - (1000 * 0.02 * 10) = 800.0
        assert calculate_balance_with_interest(customer, daily_interest_rate=0.02) == 800.0

    def test_negative_balance_with_late_days(self) -> None:
        customer = Customer(1, "Fulano", CustomerStatus.DELINQUENT, -320.50, 45, CustomerPlan.BASIC)
        result = calculate_balance_with_interest(customer, daily_interest_rate=0.02)
        assert result == pytest.approx(-32.05, abs=0.01)


class TestBuildCustomerReport:
    def test_contains_customer_main_data(self) -> None:
        customer = Customer(1, "Fulano", CustomerStatus.ACTIVE, 1000.0, 0, CustomerPlan.PRO)
        report = build_customer_report(customer, balance_with_interest=1000.0)
        assert "Fulano" in report
        assert "ACTIVE" in report
        assert "PRO" in report

    def test_delinquent_customer_includes_collection_alert(self) -> None:
        customer = Customer(2, "Beltrana", CustomerStatus.DELINQUENT, -50.0, 5, CustomerPlan.BASIC)
        report = build_customer_report(customer, balance_with_interest=-45.0)
        assert "collection" in report.lower()


class TestCustomerServiceGetCustomerStatus:
    def test_returns_status_of_existing_customer(self, service: CustomerService) -> None:
        result = service.get_customer_status(1)
        assert result.customer.id == 1
        assert result.report != ""

    def test_raises_error_for_nonexistent_customer(self, service: CustomerService) -> None:
        with pytest.raises(CustomerNotFoundError):
            service.get_customer_status(999)


class TestCustomerServiceGenerateGeneralReport:
    def test_without_filter_considers_all_customers(self, service: CustomerService) -> None:
        summary = service.generate_general_report()
        assert summary.total_active + summary.total_delinquent + summary.total_suspended == 4

    def test_with_filter_considers_only_given_status(self, service: CustomerService) -> None:
        summary = service.generate_general_report(status_filter=CustomerStatus.DELINQUENT)
        assert summary.total_active == 0
        assert summary.total_suspended == 0
        assert summary.total_delinquent == 1


class TestCustomerServiceApplyDiscount:
    def test_applies_discount_within_limit(self, service: CustomerService) -> None:
        updated_customer = service.apply_discount(1, 0.10)
        assert updated_customer.balance == pytest.approx(1500.75 * 0.90, abs=0.01)

    def test_rejects_discount_above_limit(self, service: CustomerService) -> None:
        with pytest.raises(InvalidDiscountError):
            service.apply_discount(1, 0.99)

    def test_rejects_negative_discount(self, service: CustomerService) -> None:
        with pytest.raises(InvalidDiscountError):
            service.apply_discount(1, -0.10)

    def test_raises_error_for_nonexistent_customer(self, service: CustomerService) -> None:
        with pytest.raises(CustomerNotFoundError):
            service.apply_discount(999, 0.10)
