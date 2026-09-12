from app.models import FinancialSnapshot
from app.services.financial_engine import compute_financial_metrics


def test_zero_revenue_keeps_margin_and_run_rate_safe():
    snapshot = FinancialSnapshot(
        monthly_revenue=0,
        monthly_cogs=0,
        monthly_operating_expenses=10_000,
        cash_balance=50_000,
    )

    metrics = compute_financial_metrics(snapshot)

    assert metrics["gross_margin_pct"] == 0.0
    assert metrics["net_margin_pct"] == 0.0
    assert metrics["annualized_revenue_run_rate"] == 0.0
    assert metrics["runway_months"] == 5.0


def test_zero_customers_and_zero_price_return_none_for_undefined_ratios():
    snapshot = FinancialSnapshot(
        monthly_revenue=10_000,
        monthly_cogs=4_000,
        monthly_operating_expenses=3_000,
        cash_balance=25_000,
        total_customers=0,
        churned_customers_this_month=0,
        new_customers_this_month=0,
        sales_marketing_spend=5_000,
        avg_revenue_per_account=0,
        avg_price_per_unit=0,
        avg_variable_cost_per_unit=0,
        fixed_costs_monthly=8_000,
    )

    metrics = compute_financial_metrics(snapshot)

    assert metrics["cac"] is None
    assert metrics["ltv"] is None
    assert metrics["ltv_to_cac"] is None
    assert metrics["cac_payback_months"] is None
    assert metrics["monthly_churn_rate_pct"] is None
    assert metrics["break_even_units"] is None
    assert metrics["break_even_revenue"] is None
