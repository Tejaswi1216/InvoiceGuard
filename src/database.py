import json
import hashlib
import re
import sqlite3
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, timezone
from contextlib import contextmanager

from src.schemas import Invoice, ValidationIssue


DB_PATH = Path("data/invoices.db")



@contextmanager
def get_connection(db_path=DB_PATH):
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(str(db_path))
    connection.row_factory = sqlite3.Row

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()



def initialize_database(db_path=DB_PATH):

    with get_connection(db_path) as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                file_hash TEXT NOT NULL UNIQUE,
                vendor TEXT,
                normalized_vendor TEXT,
                invoice_number TEXT,
                normalized_invoice_number TEXT,
                invoice_date TEXT,
                currency TEXT,
                total_minor INTEGER,
                status TEXT NOT NULL,
                invoice_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_invoice_identity
            ON invoices (
                normalized_vendor,
                normalized_invoice_number
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_hash TEXT NOT NULL,
                filename TEXT NOT NULL,
                invoice_number TEXT,
                reviewer TEXT NOT NULL,
                field_name TEXT NOT NULL,
                old_value TEXT,
                new_value TEXT,
                reason TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)


        connection.commit()


def calculate_file_hash(file_bytes: bytes) -> str:

    return hashlib.sha256(file_bytes).hexdigest()


def normalize_vendor(value):

    if not value:
        return ""

    return re.sub(
        r"[\W_]+",
        "",
        value.casefold()
    )


def normalize_invoice_number(value):

    if not value:
        return ""

    return re.sub(
        r"[\W_]+",
        "",
        value.casefold()
    )


def to_minor_units(value):

    if value is None:
        return None

    amount = Decimal(str(value))

    if not amount.is_finite():
        return None

    return int(
        (amount * 100).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def check_duplicates(
    invoice: Invoice,
    file_bytes: bytes,
    db_path=DB_PATH
) -> list[ValidationIssue]:

    initialize_database(db_path)

    file_hash = calculate_file_hash(file_bytes)

    vendor = normalize_vendor(invoice.vendor)

    invoice_number = normalize_invoice_number(
        invoice.invoice_number
    )

    total_minor = to_minor_units(invoice.total)

    currency = (
        invoice.currency or ""
    ).strip().upper()

    issues = []

    with get_connection(db_path) as connection:

        # Level 1: Identical file

        exact_match = connection.execute("""
            SELECT id, filename, invoice_number, status
            FROM invoices
            WHERE file_hash = ?
        """, (file_hash,)).fetchone()

        if exact_match:

            issues.append(
                ValidationIssue(
                    field="duplicate",
                    severity="error",
                    message=(
                        "Identical file already exists "
                        f"in invoice history. "
                        f"Record ID: {exact_match['id']}. "
                        f"Previous file: "
                        f"{exact_match['filename']}."
                    )
                )
            )

            return issues

        # Level 2: Same vendor and invoice number

        if vendor and invoice_number:

            identity_match = connection.execute("""
                SELECT id, filename, invoice_number, status
                FROM invoices
                WHERE normalized_vendor = ?
                AND normalized_invoice_number = ?
                LIMIT 1
            """, (
                vendor,
                invoice_number
            )).fetchone()

            if identity_match:

                issues.append(
                    ValidationIssue(
                        field="duplicate",
                        severity="error",
                        message=(
                            "An invoice with the same "
                            "vendor and invoice number "
                            "already exists. "
                            f"Record ID: "
                            f"{identity_match['id']}."
                        )
                    )
                )

                return issues

        # Level 3: Similar invoice details

        if (
            vendor
            and invoice.invoice_date
            and currency
            and total_minor is not None
        ):

            similar_match = connection.execute("""
                SELECT id, filename, invoice_number, status
                FROM invoices
                WHERE normalized_vendor = ?
                AND invoice_date = ?
                AND currency = ?
                AND total_minor = ?
                LIMIT 1
            """, (
                vendor,
                invoice.invoice_date,
                currency,
                total_minor
            )).fetchone()

            if similar_match:

                issues.append(
                    ValidationIssue(
                        field="duplicate",
                        severity="warning",
                        message=(
                            "Potential duplicate: another "
                            "invoice has the same vendor, "
                            "date, currency and total. "
                            f"Record ID: "
                            f"{similar_match['id']}. "
                            "Human review is required."
                        )
                    )
                )

    return issues


def save_invoice(
    invoice: Invoice,
    file_bytes: bytes,
    filename: str,
    status: str,
    db_path=DB_PATH
):

    initialize_database(db_path)

    file_hash = calculate_file_hash(file_bytes)

    with get_connection(db_path) as connection:

        cursor = connection.execute("""
            INSERT INTO invoices (
                filename,
                file_hash,
                vendor,
                normalized_vendor,
                invoice_number,
                normalized_invoice_number,
                invoice_date,
                currency,
                total_minor,
                status,
                invoice_json,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            filename,
            file_hash,
            invoice.vendor,
            normalize_vendor(invoice.vendor),
            invoice.invoice_number,
            normalize_invoice_number(
                invoice.invoice_number
            ),
            invoice.invoice_date,
            (invoice.currency or "").strip().upper(),
            to_minor_units(invoice.total),
            status,
            invoice.model_dump_json(),
            datetime.now(timezone.utc).isoformat()
        ))

        connection.commit()

        return cursor.lastrowid


def get_invoice_history(db_path=DB_PATH):

    initialize_database(db_path)

    with get_connection(db_path) as connection:

        rows = connection.execute("""
            SELECT
                id,
                filename,
                vendor,
                invoice_number,
                invoice_date,
                currency,
                total_minor,
                status,
                created_at
            FROM invoices
            ORDER BY id DESC
        """).fetchall()

        history = []

        for row in rows:

            record = dict(row)

            total_minor = record.pop("total_minor")

            record["total"] = (
                total_minor / 100
                if total_minor is not None
                else None
            )

            history.append(record)

        return history
    
def log_corrections(
    previous_invoice: Invoice,
    corrected_invoice: Invoice,
    file_bytes: bytes,
    filename: str,
    reviewer: str,
    reason: str,
    db_path=DB_PATH
):

    if not reviewer.strip():
        raise ValueError("Reviewer name is required.")

    if not reason.strip():
        raise ValueError("Correction reason is required.")

    initialize_database(db_path)

    previous_data = previous_invoice.model_dump()
    corrected_data = corrected_invoice.model_dump()

    excluded_fields = {
        "evidence",
        "extraction_warnings"
    }

    file_hash = calculate_file_hash(file_bytes)

    timestamp = datetime.now(
        timezone.utc
    ).isoformat()

    changes = []

    for field, old_value in previous_data.items():

        if field in excluded_fields:
            continue

        new_value = corrected_data.get(field)

        if old_value != new_value:

            changes.append((
                file_hash,
                filename,
                corrected_invoice.invoice_number,
                reviewer.strip(),
                field,
                json.dumps(
                    old_value,
                    ensure_ascii=False
                ),
                json.dumps(
                    new_value,
                    ensure_ascii=False
                ),
                reason.strip(),
                timestamp
            ))

    if not changes:
        return 0

    with get_connection(db_path) as connection:

        connection.executemany("""
            INSERT INTO audit_log (
                file_hash,
                filename,
                invoice_number,
                reviewer,
                field_name,
                old_value,
                new_value,
                reason,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, changes)

    return len(changes)


def get_audit_history(db_path=DB_PATH):

    initialize_database(db_path)

    with get_connection(db_path) as connection:

        rows = connection.execute("""
            SELECT
                id,
                filename,
                invoice_number,
                reviewer,
                field_name,
                old_value,
                new_value,
                reason,
                created_at
            FROM audit_log
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]

