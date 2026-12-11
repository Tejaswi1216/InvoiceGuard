
from pydantic import BaseModel, Field


class FieldEvidence(BaseModel):
    field: str
    page: int | None = None
    source_text: str | None = None


class LineItem(BaseModel):
    description: str | None = None
    quantity: float | None = None
    unit_price: float | None = None
    amount: float | None = None


class Invoice(BaseModel):
    vendor: str | None = None
    vendor_address: str | None = None
    invoice_number: str | None = None

    invoice_date: str | None = None
    due_date: str | None = None
    purchase_order_number: str | None = None

    currency: str | None = None

    line_items: list[LineItem] = Field(default_factory=list)

    subtotal: float | None = None
    tax_amount: float | None = None
    discount: float | None = None
    shipping: float | None = None
    total: float | None = None

    evidence: list[FieldEvidence] = Field(default_factory=list)
    extraction_warnings: list[str] = Field(default_factory=list)


class ValidationIssue(BaseModel):
    field: str
    severity: str
    message: str


class ValidationResult(BaseModel):
    status: str
    issues: list[ValidationIssue] = Field(default_factory=list)
