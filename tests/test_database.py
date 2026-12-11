
import pytest

from src.schemas import Invoice
from src.database import (
    initialize_database,
    calculate_file_hash,
    normalize_vendor,
    normalize_invoice_number,
    check_duplicates,
    save_invoice,
    get_invoice_history,
    log_corrections,
    get_audit_history
)


@pytest.fixture
def db_path(tmp_path):

    path = tmp_path / "test_invoices.db"

    initialize_database(path)

    return path


@pytest.fixture
def sample_invoice():

    return Invoice(
        vendor="ABC OFFICE SUPPLIES LTD",
        invoice_number="INV-2026-001",
        invoice_date="2026-12-01",
        due_date="2026-12-31",
        currency="GBP",
        subtotal=1000,
        tax_amount=200,
        discount=0,
        shipping=0,
        total=1200
    )


@pytest.fixture
def recorded_invoice(db_path, sample_invoice):

    save_invoice(
        sample_invoice,
        b"original-invoice",
        "original.pdf",
        "CHECKS_PASSED",
        db_path
    )

    return sample_invoice


def test_file_hash():

    assert calculate_file_hash(
        b"invoice"
    ) == calculate_file_hash(
        b"invoice"
    )

    assert calculate_file_hash(
        b"invoice-one"
    ) != calculate_file_hash(
        b"invoice-two"
    )


def test_vendor_normalization():

    assert normalize_vendor(
        "ABC Office Supplies Ltd."
    ) == normalize_vendor(
        "ABC OFFICE SUPPLIES LTD"
    )


def test_invoice_number_normalization():

    assert normalize_invoice_number(
        "INV-2026-001"
    ) == normalize_invoice_number(
        "inv 2026 001"
    )


def test_new_invoice(db_path, sample_invoice):

    issues = check_duplicates(
        sample_invoice,
        b"new-invoice",
        db_path
    )

    assert len(issues) == 0


def test_exact_duplicate(
    db_path,
    recorded_invoice
):

    issues = check_duplicates(
        recorded_invoice,
        b"original-invoice",
        db_path
    )

    assert any(
        issue.severity == "error"
        for issue in issues
    )


def test_cross_format_duplicate(
    db_path,
    recorded_invoice
):

    issues = check_duplicates(
        recorded_invoice,
        b"different-file-format",
        db_path
    )

    assert any(
        issue.severity == "error"
        for issue in issues
    )


def test_normalized_duplicate(
    db_path,
    recorded_invoice
):

    modified = recorded_invoice.model_copy(
        deep=True
    )

    modified.vendor = "abc office supplies ltd."
    modified.invoice_number = "inv 2026 001"

    issues = check_duplicates(
        modified,
        b"modified-document",
        db_path
    )

    assert any(
        issue.severity == "error"
        for issue in issues
    )


def test_potential_duplicate(
    db_path,
    recorded_invoice
):

    modified = recorded_invoice.model_copy(
        deep=True
    )

    modified.invoice_number = "INV-2026-999"

    issues = check_duplicates(
        modified,
        b"potential-duplicate",
        db_path
    )

    assert any(
        issue.severity == "warning"
        for issue in issues
    )

    assert not any(
        issue.severity == "error"
        for issue in issues
    )


def test_distinct_invoice(
    db_path,
    recorded_invoice
):

    modified = recorded_invoice.model_copy(
        deep=True
    )

    modified.vendor = "NEW SUPPLIER LTD"
    modified.invoice_number = "INV-2026-002"

    issues = check_duplicates(
        modified,
        b"distinct-invoice",
        db_path
    )

    assert len(issues) == 0


def test_invoice_history(
    db_path,
    recorded_invoice
):

    history = get_invoice_history(db_path)

    assert len(history) == 1

    assert history[0]["invoice_number"] == (
        "INV-2026-001"
    )

    assert history[0]["status"] == (
        "CHECKS_PASSED"
    )


def test_audit_logging(
    db_path,
    sample_invoice
):

    corrected = sample_invoice.model_copy(
        deep=True
    )

    corrected.total = 1300

    count = log_corrections(
        previous_invoice=sample_invoice,
        corrected_invoice=corrected,
        file_bytes=b"audit-test",
        filename="test.pdf",
        reviewer="Test Reviewer",
        reason="Simulated correction",
        db_path=db_path
    )

    history = get_audit_history(db_path)

    assert count == 1
    assert len(history) == 1
    assert history[0]["field_name"] == "total"
    assert history[0]["reviewer"] == "Test Reviewer"

    assert float(
        history[0]["old_value"]
    ) == 1200

    assert float(
        history[0]["new_value"]
    ) == 1300


def test_audit_no_changes(
    db_path,
    sample_invoice
):

    count = log_corrections(
        previous_invoice=sample_invoice,
        corrected_invoice=sample_invoice.model_copy(
            deep=True
        ),
        file_bytes=b"unchanged-invoice",
        filename="unchanged.pdf",
        reviewer="Test Reviewer",
        reason="No modifications",
        db_path=db_path
    )

    assert count == 0
    assert len(get_audit_history(db_path)) == 0
