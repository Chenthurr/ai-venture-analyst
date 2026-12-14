import pytest
from pydantic import ValidationError

from app.schemas import FinancialSnapshotIn, ProjectCreate, UserCreate
from app.security import hash_password, verify_password
from app.models import FinancialSnapshot
from app.services.financial_engine import compute_financial_metrics


def test_password_rejects_more_than_72_utf8_bytes():
    with pytest.raises(ValidationError):
        UserCreate(email="test@example.com", password="é" * 37)
    with pytest.raises(ValueError):
        hash_password("a" * 73)


def test_long_password_cannot_authenticate_using_shared_prefix():
    hashed = hash_password("a" * 72)
    assert verify_password("a" * 72, hashed)
    assert not verify_password("a" * 72 + "b", hashed)


@pytest.mark.parametrize("field,value", [
    ("monthly_revenue", -1),
    ("monthly_cogs", -1),
    ("cash_balance", -1),
    ("total_customers", -1),
    ("years_to_exit", 0),
    ("discount_rate", 0.03),
    ("tax_rate", 1.01),
    ("annual_capex", -1),
    ("annual_depreciation_amortization", -1),
    ("anticipated_roi", 0),
])
def test_financial_inputs_reject_invalid_values(field, value):
    with pytest.raises(ValidationError):
        FinancialSnapshotIn(**{field: value})


def test_break_even_undefined_for_negative_contribution_margin():
    fs = FinancialSnapshot(
        monthly_revenue=1000, monthly_cogs=500,
        monthly_operating_expenses=300, cash_balance=10000,
        avg_price_per_unit=10, avg_variable_cost_per_unit=15,
        fixed_costs_monthly=1000,
    )
    metrics = compute_financial_metrics(fs)
    assert metrics["break_even_units"] is None
    assert metrics["break_even_revenue"] is None
    assert metrics["contribution_margin_pct"] == -50.0


def test_financial_inputs_reject_non_finite_numbers():
    for value in (float("nan"), float("inf"), float("-inf")):
        with pytest.raises(ValidationError):
            FinancialSnapshotIn(monthly_revenue=value)


def test_empty_jwt_secret_is_replaced_with_random_secret():
    from app.config import Settings

    settings = Settings(_env_file=None, jwt_secret="")
    assert len(settings.jwt_secret) >= 32
    assert settings.jwt_secret != ""


def test_user_email_is_normalized_and_full_name_is_trimmed():
    payload = UserCreate(email="  TEST@Example.com  ", password="password123", full_name="  Alex Example  ")
    assert str(payload.email) == "test@example.com"
    assert payload.full_name == "Alex Example"


def test_blank_company_name_is_rejected_after_trimming():
    with pytest.raises(ValidationError):
        ProjectCreate(company_name="   ")
