
from decimal import Decimal
from datetime import date

from src.schemas import (
    Invoice,
    ValidationIssue,
    ValidationResult
)


TOLERANCE = Decimal("0.01")


def money(value):
    return Decimal(str(value))


def validate_invoice(invoice: Invoice) -> ValidationResult:

    issues = []

    def add_issue(field, severity, message):
        issues.append(
            ValidationIssue(
                field=field,
                severity=severity,
                message=message
            )
        )

    # 1. Required field validation

    required_fields = {
        "vendor": invoice.vendor,
        "invoice_number": invoice.invoice_number,
        "invoice_date": invoice.invoice_date,
        "currency": invoice.currency,
        "subtotal": invoice.subtotal,
        "total": invoice.total
    }

    for field, value in required_fields.items():
        if value is None or (
            isinstance(value, str) and not value.strip()
        ):
            add_issue(
                field,
                "error",
                f"Required field '{field}' is missing."
            )

    # 2. Currency validation

    if invoice.currency and invoice.currency.upper() != "GBP":
        add_issue(
            "currency",
            "warning",
            "Non-GBP currency requires manual review."
        )

    # 3. Date validation

    parsed_dates = {}

    for field in ["invoice_date", "due_date"]:
        value = getattr(invoice, field)

        if value:
            try:
                parsed_dates[field] = date.fromisoformat(value)
            except ValueError:
                add_issue(
                    field,
                    "error",
                    f"Invalid date format: {value}"
                )

    if (
        "invoice_date" in parsed_dates
        and "due_date" in parsed_dates
    ):
        if parsed_dates["due_date"] < parsed_dates["invoice_date"]:
            add_issue(
                "due_date",
                "error",
                "Due date occurs before invoice date."
            )

    if not invoice.due_date:
        add_issue(
            "due_date",
            "warning",
            "Due date is missing."
        )

    # 4. Monetary value validation

    monetary_fields = [
        "subtotal",
        "tax_amount",
        "discount",
        "shipping",
        "total"
    ]

    for field in monetary_fields:
        value = getattr(invoice, field)

        if value is not None:
            amount = money(value)

            if not amount.is_finite():
                add_issue(
                    field,
                    "error",
                    "Invalid non-finite monetary value."
                )
            elif amount < 0:
                add_issue(
                    field,
                    "warning",
                    "Negative amount requires manual review."
                )

    # 5. Line item validation

    if not invoice.line_items:
        add_issue(
            "line_items",
            "error",
            "No line items were extracted."
        )

    line_total = Decimal("0")
    all_amounts_available = bool(invoice.line_items)

    for index, item in enumerate(invoice.line_items, start=1):

        field = f"line_items[{index}]"

        if not item.description or not item.description.strip():
            add_issue(
                field,
                "warning",
                f"Line item {index} has no description."
            )

        values = [
            item.quantity,
            item.unit_price,
            item.amount
        ]

        if any(value is None for value in values):
            add_issue(
                field,
                "warning",
                f"Line item {index} has missing values."
            )

        if any(
            value is not None
            and not money(value).is_finite()
            for value in values
        ):
            add_issue(
                field,
                "error",
                f"Line item {index} contains invalid numbers."
            )
            all_amounts_available = False
            continue

        if any(
            value is not None and money(value) < 0
            for value in values
        ):
            add_issue(
                field,
                "warning",
                f"Line item {index} contains negative values."
            )

        if item.amount is None:
            all_amounts_available = False
        else:
            line_total += money(item.amount)

        if all(value is not None for value in values):

            expected = (
                money(item.quantity)
                * money(item.unit_price)
            )

            actual = money(item.amount)

            if abs(expected - actual) > TOLERANCE:
                add_issue(
                    field,
                    "error",
                    f"Line item {index}: expected "
                    f"{expected:.2f}, found {actual:.2f}."
                )

    # 6. Subtotal verification

    if (
        invoice.subtotal is not None
        and money(invoice.subtotal).is_finite()
        and all_amounts_available
    ):
        actual_subtotal = money(invoice.subtotal)

        if abs(line_total - actual_subtotal) > TOLERANCE:
            add_issue(
                "subtotal",
                "error",
                f"Line items sum to {line_total:.2f}, "
                f"but subtotal is {actual_subtotal:.2f}."
            )

    # 7. Grand total verification

    components = [
        invoice.subtotal,
        invoice.tax_amount,
        invoice.discount,
        invoice.shipping,
        invoice.total
    ]

    if all(
        value is not None and money(value).is_finite()
        for value in components
    ):
        expected_total = (
            money(invoice.subtotal)
            + money(invoice.tax_amount)
            + money(invoice.shipping)
            - money(invoice.discount)
        )

        actual_total = money(invoice.total)

        if abs(expected_total - actual_total) > TOLERANCE:
            difference = actual_total - expected_total

            add_issue(
                "total",
                "error",
                f"Expected total {expected_total:.2f}, "
                f"invoice total {actual_total:.2f}. "
                f"Difference: {difference:.2f}."
            )
    else:
        add_issue(
            "total",
            "warning",
            "Grand total cannot be fully verified "
            "because financial components are missing "
            "or invalid."
        )

    # 8. AI extraction warnings

    for warning in invoice.extraction_warnings:
        add_issue(
            "extraction",
            "warning",
            warning
        )

    # 9. Overall validation status

    if any(issue.severity == "error" for issue in issues):
        status = "VALIDATION_FAILED"

    elif issues:
        status = "REVIEW_REQUIRED"

    else:
        status = "CHECKS_PASSED"

    return ValidationResult(
        status=status,
        issues=issues
    )
