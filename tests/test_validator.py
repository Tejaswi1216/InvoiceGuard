
import pytest

from src.schemas import Invoice, LineItem
from src.validator import validate_invoice


@pytest.fixture
def valid_invoice():

    return Invoice(
        vendor="ABC OFFICE SUPPLIES LTD",
        invoice_number="INV-2026-001",
        invoice_date="2026-12-01",
        due_date="2026-12-31",
        currency="GBP",
        line_items=[
            LineItem(
                description="Office Chairs",
                quantity=10,
                unit_price=100,
                amount=1000
            )
        ],
        subtotal=1000,
        tax_amount=200,
        discount=0,
        shipping=0,
        total=1200
    )


def test_valid_invoice(valid_invoice):

    result = validate_invoice(valid_invoice)

    assert result.status == "CHECKS_PASSED"
    assert len(result.issues) == 0


def test_incorrect_total(valid_invoice):

    valid_invoice.total = 1500

    result = validate_invoice(valid_invoice)

    assert result.status == "VALIDATION_FAILED"
    assert any(
        issue.field == "total"
        for issue in result.issues
    )


def test_missing_invoice_number(valid_invoice):

    valid_invoice.invoice_number = None

    result = validate_invoice(valid_invoice)

    assert result.status == "VALIDATION_FAILED"
    assert any(
        issue.field == "invoice_number"
        for issue in result.issues
    )


def test_incorrect_line_item_amount(valid_invoice):

    valid_invoice.line_items[0].amount = 900

    result = validate_invoice(valid_invoice)

    assert result.status == "VALIDATION_FAILED"


def test_incorrect_subtotal(valid_invoice):

    valid_invoice.subtotal = 1100

    result = validate_invoice(valid_invoice)

    assert result.status == "VALIDATION_FAILED"


def test_due_date_before_invoice_date(valid_invoice):

    valid_invoice.due_date = "2026-11-30"

    result = validate_invoice(valid_invoice)

    assert result.status == "VALIDATION_FAILED"


def test_missing_due_date(valid_invoice):

    valid_invoice.due_date = None

    result = validate_invoice(valid_invoice)

    assert result.status == "REVIEW_REQUIRED"


def test_unsupported_currency(valid_invoice):

    valid_invoice.currency = "USD"

    result = validate_invoice(valid_invoice)

    assert result.status == "REVIEW_REQUIRED"


def test_missing_line_items(valid_invoice):

    valid_invoice.line_items = []

    result = validate_invoice(valid_invoice)

    assert result.status != "CHECKS_PASSED"


def test_extraction_warning(valid_invoice):

    valid_invoice.extraction_warnings = [
        "Document contains unclear text."
    ]

    result = validate_invoice(valid_invoice)

    assert result.status == "REVIEW_REQUIRED"
