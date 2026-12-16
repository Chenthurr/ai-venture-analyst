from datetime import datetime
from typing import Optional, List, Dict, Any

from pydantic import BaseModel, EmailStr, Field, field_validator, ConfigDict


# ---------- Auth ----------

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    full_name: Optional[str] = Field(default=None, max_length=120)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> EmailStr:
        return str(value).strip().lower()

    @field_validator("full_name")
    @classmethod
    def normalize_full_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("password")
    @classmethod
    def validate_password_bytes(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must not exceed 72 UTF-8 bytes")
        return value


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: str
    email: str
    full_name: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Projects ----------

class ProjectCreate(BaseModel):
    company_name: str = Field(min_length=1, max_length=160)

    @field_validator("company_name")
    @classmethod
    def normalize_company_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Company name cannot be blank")
        return cleaned
    industry: Optional[str] = Field(default=None, max_length=120)
    country: Optional[str] = Field(default=None, max_length=120)
    stage: Optional[str] = Field(default=None, max_length=40)
    founders: Optional[str] = Field(default=None, max_length=500)
    one_liner: Optional[str] = Field(default=None, max_length=500)


class ProjectUpdate(BaseModel):
    company_name: Optional[str] = Field(default=None, min_length=1, max_length=160)

    @field_validator("company_name")
    @classmethod
    def normalize_updated_company_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Company name cannot be blank")
        return cleaned
    industry: Optional[str] = Field(default=None, max_length=120)
    country: Optional[str] = Field(default=None, max_length=120)
    stage: Optional[str] = Field(default=None, max_length=40)
    founders: Optional[str] = Field(default=None, max_length=500)
    one_liner: Optional[str] = Field(default=None, max_length=500)


class ProjectOut(BaseModel):
    id: str
    company_name: str
    industry: Optional[str]
    country: Optional[str]
    stage: Optional[str]
    founders: Optional[str]
    one_liner: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ---------- Documents ----------

class DocumentOut(BaseModel):
    id: str
    filename: str
    file_type: str
    doc_category: Optional[str]
    status: str
    summary: Optional[str]
    error_message: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


# ---------- Financials ----------

class FinancialSnapshotIn(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)

    label: Optional[str] = "Current"
    monthly_revenue: float = Field(default=0, ge=0)
    monthly_cogs: float = Field(default=0, ge=0)
    monthly_operating_expenses: float = Field(default=0, ge=0)
    cash_balance: float = Field(default=0, ge=0)
    new_customers_this_month: int = Field(default=0, ge=0)
    total_customers: int = Field(default=0, ge=0)
    churned_customers_this_month: int = Field(default=0, ge=0)
    sales_marketing_spend: float = Field(default=0, ge=0)
    avg_revenue_per_account: float = Field(default=0, ge=0)
    avg_price_per_unit: float = Field(default=0, ge=0)
    avg_variable_cost_per_unit: float = Field(default=0, ge=0)
    fixed_costs_monthly: float = Field(default=0, ge=0)
    tax_rate: float = Field(default=0.25, ge=0, le=1)
    annual_depreciation_amortization: float = Field(default=0, ge=0)
    annual_capex: float = Field(default=0, ge=0)
    annual_change_in_nwc: float = Field(default=0, ge=-1_000_000_000_000, le=1_000_000_000_000)
    projected_annual_growth_rate: float = Field(default=0.20, ge=-1, le=10)
    discount_rate: float = Field(default=0.35, gt=0.03, le=2)
    exit_multiple_revenue: float = Field(default=5.0, ge=0)
    years_to_exit: int = Field(default=5, ge=1, le=30)
    anticipated_roi: float = Field(default=10.0, gt=0)
    investment_amount_requested: float = Field(default=0, ge=0)
    industry_revenue_multiple: float = Field(default=6.0, ge=0)


class FinancialSnapshotOut(FinancialSnapshotIn):
    id: str
    project_id: str
    created_at: datetime

    model_config = {"from_attributes": True}


class FinancialMetricsOut(BaseModel):
    gross_margin_pct: float
    operating_margin_pct: float
    net_margin_pct: float = Field(description="Legacy alias for operating_margin_pct; not true net margin.")
    net_burn_monthly: float
    runway_months: Optional[float]
    cac: Optional[float]
    ltv: Optional[float]
    ltv_to_cac: Optional[float]
    cac_payback_months: Optional[float]
    ebitda_monthly: float
    break_even_units: Optional[float]
    break_even_revenue: Optional[float]
    contribution_margin_pct: Optional[float]
    monthly_churn_rate_pct: Optional[float]
    annualized_revenue_run_rate: float


class ValuationMethodResult(BaseModel):
    method: str
    estimated_valuation: float
    details: Dict[str, Any]
    notes: str


class ValuationOut(BaseModel):
    methods: List[ValuationMethodResult]
    blended_valuation: float
    blend_method: str
    included_method_range: Dict[str, Any]


# ---------- Analysis ----------

class AnalysisRequest(BaseModel):
    force_refresh: bool = False


class AnalysisOut(BaseModel):
    id: str
    project_id: str
    executive_summary: Optional[str]
    swot: Optional[Dict[str, Any]]
    scores: Optional[Dict[str, Any]]
    risk_scores: Optional[Dict[str, Any]] = None
    investment_memo: Optional[str]
    citations: Optional[List[Dict[str, Any]]]
    financial_metrics: Optional[Dict[str, Any]]
    valuation: Optional[Dict[str, Any]]
    model_used: Optional[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True, protected_namespaces=())


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)


class ChatResponse(BaseModel):
    answer: str
    citations: List[Dict[str, Any]]


# ---------- Dashboard ----------

class ProjectSummary(BaseModel):
    id: str
    company_name: str
    industry: Optional[str]
    stage: Optional[str]
    overall_score: Optional[float]
    blended_valuation: Optional[float]
    net_burn_monthly: Optional[float]
    runway_months: Optional[float]
    has_analysis: bool
    has_financials: bool


class RiskHeatmapEntry(BaseModel):
    project_id: str
    company_name: str
    risk_scores: Dict[str, int]  # category -> 0-100 (100 = low risk)


class DashboardSummary(BaseModel):
    total_projects: int
    stage_breakdown: Dict[str, int]
    avg_overall_score: Optional[float]
    total_blended_valuation: float
    total_monthly_burn: float
    projects: List[ProjectSummary]
    risk_heatmap: List[RiskHeatmapEntry]
