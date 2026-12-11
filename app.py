
import hashlib
import sqlite3

import fitz
import pandas as pd
import streamlit as st

from src.extractor import extract_invoice
from src.validator import validate_invoice
from src.schemas import Invoice, LineItem, ValidationResult
from src.database import (
    initialize_database,
    check_duplicates,
    save_invoice,
    get_invoice_history,
    log_corrections,
    get_audit_history
)


# --------------------------------------------------
# Page configuration
# --------------------------------------------------

st.set_page_config(
    page_title="InvoiceGuard",
    page_icon="🛡️",
    layout="wide"
)

initialize_database()


# --------------------------------------------------
# Session state
# --------------------------------------------------

defaults = {
    "invoice": None,
    "original_invoice": None,
    "file_hash": None,
    "validation": None,
    "saved": False
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# --------------------------------------------------
# Helper functions
# --------------------------------------------------


def combined_validation(invoice, file_bytes):

    result = validate_invoice(invoice)

    duplicate_issues = check_duplicates(
        invoice,
        file_bytes
    )

    original_invoice = st.session_state.get(
        "original_invoice"
    )

    if original_invoice is not None:

        original_duplicate_issues = check_duplicates(
            original_invoice,
            file_bytes
        )

        existing_issues = {
            (issue.field, issue.severity, issue.message)
            for issue in duplicate_issues
        }

        for issue in original_duplicate_issues:

            issue_key = (
                issue.field,
                issue.severity,
                issue.message
            )

            if issue_key not in existing_issues:

                duplicate_issues.append(issue)
                existing_issues.add(issue_key)

    issues = result.issues + duplicate_issues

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


def format_money(value, currency):

    if value is None:
        return "Not available"

    return f"{currency or ''} {value:,.2f}"


def preview_document(file_bytes, filename):

    if filename.lower().endswith(".pdf"):

        try:
            with fitz.open(
                stream=file_bytes,
                filetype="pdf"
            ) as document:

                st.caption(
                    f"Document contains {len(document)} page(s)"
                )

                for index, page in enumerate(document):

                    st.caption(f"Page {index + 1}")

                    pixmap = page.get_pixmap(
                        matrix=fitz.Matrix(1.5, 1.5)
                    )

                    st.image(
                        pixmap.tobytes("png"),
                        use_container_width=True
                    )

        except Exception:
            st.error("Unable to preview this PDF.")

    else:
        st.image(
            file_bytes,
            use_container_width=True
        )


def display_validation(result):

    if result.status == "CHECKS_PASSED":

        st.success(
            "Automated checks passed. "
            "Human authorization is still required."
        )

    elif result.status == "REVIEW_REQUIRED":

        st.warning(
            "Human review required before proceeding."
        )

    else:

        st.error(
            "Validation failed. "
            "Do not proceed with payment."
        )

    for issue in result.issues:

        message = f"{issue.field}: {issue.message}"

        if issue.severity == "error":
            st.error(message)

        else:
            st.warning(message)


# --------------------------------------------------
# Header and navigation
# --------------------------------------------------

st.title("🛡️ InvoiceGuard")

st.caption(
    "AI-assisted invoice extraction, "
    "financial validation and duplicate detection"
)

st.sidebar.title("InvoiceGuard")

section = st.sidebar.radio(
    "Navigation",
    [
        "Verify Invoice",
        "Invoice History",
        "Audit History",
        "About"
    ]
)

st.sidebar.divider()

st.sidebar.info(
    "Decision-support tool only. "
    "InvoiceGuard does not authorize or execute payments."
)


# --------------------------------------------------
# Invoice verification
# --------------------------------------------------

if section == "Verify Invoice":

    st.subheader("Upload an invoice")

    st.caption(
        "Prototype: use synthetic or authorized "
        "test documents only. Uploaded documents "
        "are sent to the Gemini API for extraction."
    )

    uploaded_file = st.file_uploader(
        "Select PDF or scanned invoice",
        type=["pdf", "png", "jpg", "jpeg"]
    )

    if uploaded_file is not None:

        file_bytes = uploaded_file.getvalue()

        current_hash = hashlib.sha256(
            file_bytes
        ).hexdigest()

        if current_hash != st.session_state.file_hash:

            st.session_state.invoice = None
            st.session_state.original_invoice = None
            st.session_state.validation = None
            st.session_state.saved = False
            st.session_state.file_hash = current_hash

        if len(file_bytes) > 10 * 1024 * 1024:

            st.error("Maximum file size is 10 MB.")
            st.stop()

        st.caption(
            f"File: {uploaded_file.name} | "
            f"{len(file_bytes) / 1024:.1f} KB"
        )

        if st.button(
            "Extract and Verify Invoice",
            type="primary"
        ):

            st.session_state.invoice = None
            st.session_state.original_invoice = None
            st.session_state.validation = None
            st.session_state.saved = False

            try:

                with st.spinner(
                    "Extracting and verifying invoice..."
                ):

                    invoice = extract_invoice(
                        file_bytes,
                        uploaded_file.name
                    )

                    result = combined_validation(
                        invoice,
                        file_bytes
                    )

                    st.session_state.invoice = invoice

                    st.session_state.original_invoice = (
                        invoice.model_copy(deep=True)
                    )

                    st.session_state.validation = result

            except Exception as error:

                if getattr(error, "code", None) == 503:

                    st.error(
                        "The AI service is temporarily "
                        "unavailable. Please retry shortly."
                    )

                else:

                    st.error(
                        "Invoice extraction failed. "
                        "Check the file and API configuration."
                    )

                st.stop()

        invoice = st.session_state.invoice

        if invoice is not None:

            result = st.session_state.validation

            st.divider()

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Invoice Total",
                format_money(
                    invoice.total,
                    invoice.currency
                )
            )

            col2.metric(
                "Line Items",
                len(invoice.line_items)
            )

            col3.metric(
                "Risk Flags",
                len(result.issues)
            )

            display_validation(result)

            left, right = st.columns(2)

            with left:

                st.subheader("Original Document")

                preview_document(
                    file_bytes,
                    uploaded_file.name
                )

            with right:

                st.subheader("Extracted Information")

                st.table(pd.DataFrame([
                    ["Vendor", invoice.vendor],
                    ["Vendor Address", invoice.vendor_address],
                    ["Invoice Number", invoice.invoice_number],
                    ["Invoice Date", invoice.invoice_date],
                    ["Due Date", invoice.due_date],
                    ["Purchase Order", invoice.purchase_order_number],
                    ["Currency", invoice.currency]
                ], columns=["Field", "Extracted Value"]))

                st.subheader("Financial Summary")

                st.table(pd.DataFrame([
                    ["Subtotal", invoice.subtotal],
                    ["Tax", invoice.tax_amount],
                    ["Discount", invoice.discount],
                    ["Shipping", invoice.shipping],
                    ["Total", invoice.total]
                ], columns=["Field", "Amount"]))

            st.subheader("Extracted Line Items")

            if invoice.line_items:

                st.dataframe(
                    pd.DataFrame([
                        item.model_dump()
                        for item in invoice.line_items
                    ]),
                    use_container_width=True,
                    hide_index=True
                )

            else:
                st.warning("No line items extracted.")

            with st.expander("Source Evidence"):

                st.caption(
                    "AI-reported evidence. "
                    "Compare against the original document."
                )

                if invoice.evidence:

                    st.dataframe(
                        pd.DataFrame([
                            item.model_dump()
                            for item in invoice.evidence
                        ]),
                        use_container_width=True,
                        hide_index=True
                    )

                else:
                    st.info("No source evidence returned.")

            # --------------------------------------
            # Human correction
            # --------------------------------------

            
            edit_key = (
                f"edit_{current_hash}_"
                + hashlib.sha256(
                    invoice.model_dump_json().encode()
                ).hexdigest()
            )

            with st.expander("Correct Extracted Information"):

                st.caption(
                    "Compare values with the original invoice. "
                    "Leave unavailable information blank. "
                    "All corrections will be revalidated."
                )

                with st.form(key=f"correction_{edit_key}"):

                    disabled = st.session_state.saved

                    vendor = st.text_input(
                        "Vendor Name",
                        value=invoice.vendor or "",
                        disabled=disabled
                    )

                    vendor_address = st.text_input(
                        "Vendor Address",
                        value=invoice.vendor_address or "",
                        disabled=disabled
                    )

                    invoice_number = st.text_input(
                        "Invoice Number",
                        value=invoice.invoice_number or "",
                        disabled=disabled
                    )

                    c1, c2 = st.columns(2)

                    invoice_date = c1.text_input(
                        "Invoice Date (YYYY-MM-DD)",
                        value=invoice.invoice_date or "",
                        disabled=disabled
                    )

                    due_date = c2.text_input(
                        "Due Date (YYYY-MM-DD)",
                        value=invoice.due_date or "",
                        disabled=disabled
                    )

                    purchase_order = st.text_input(
                        "Purchase Order Number",
                        value=invoice.purchase_order_number or "",
                        disabled=disabled
                    )

                    currency = st.text_input(
                        "Currency",
                        value=invoice.currency or "",
                        disabled=disabled
                    )

                    st.markdown("**Financial Information**")

                    c1, c2 = st.columns(2)

                    subtotal = c1.number_input(
                        "Subtotal",
                        value=invoice.subtotal,
                        format="%.2f",
                        disabled=disabled
                    )

                    tax = c2.number_input(
                        "Tax",
                        value=invoice.tax_amount,
                        format="%.2f",
                        disabled=disabled
                    )

                    discount = c1.number_input(
                        "Discount",
                        value=invoice.discount,
                        format="%.2f",
                        disabled=disabled
                    )

                    shipping = c2.number_input(
                        "Shipping",
                        value=invoice.shipping,
                        format="%.2f",
                        disabled=disabled
                    )

                    total = st.number_input(
                        "Invoice Total",
                        value=invoice.total,
                        format="%.2f",
                        disabled=disabled
                    )

                    st.markdown("**Edit Line Items**")

                    items_df = pd.DataFrame(
                        [
                            item.model_dump()
                            for item in invoice.line_items
                        ],
                        columns=[
                            "description",
                            "quantity",
                            "unit_price",
                            "amount"
                        ]
                    )

                    edited_items = st.data_editor(
                        items_df,
                        num_rows="dynamic",
                        hide_index=True,
                        disabled=disabled,
                        column_config={
                            "description": st.column_config.TextColumn(
                                "Description"
                            ),
                            "quantity": st.column_config.NumberColumn(
                                "Quantity"
                            ),
                            "unit_price": st.column_config.NumberColumn(
                                "Unit Price",
                                format="%.2f"
                            ),
                            "amount": st.column_config.NumberColumn(
                                "Amount",
                                format="%.2f"
                            )
                        }
                    )

                    st.markdown("**Correction Accountability**")

                    reviewer = st.text_input(
                        "Reviewer Name",
                        placeholder="Enter your name",
                        disabled=disabled
                    )

                    correction_reason = st.text_area(
                        "Reason for Correction",
                        placeholder=(
                            "Explain why the extracted "
                            "information needs correction."
                        ),
                        disabled=disabled
                    )


                    submitted = st.form_submit_button(
                        "Apply Corrections and Revalidate",
                        disabled=disabled
                    )

                    if submitted:

                        try:

                            corrected_items = []

                            for row in edited_items.to_dict(
                                orient="records"
                            ):

                                cleaned_row = {
                                    key: None if pd.isna(value)
                                    else value
                                    for key, value in row.items()
                                }

                                if all(
                                    value is None
                                    for value in cleaned_row.values()
                                ):
                                    continue

                                corrected_items.append(
                                    LineItem.model_validate(
                                        cleaned_row
                                    )
                                )

                            original = (
                                st.session_state.original_invoice
                            )

                            corrected = Invoice(
                                vendor=vendor.strip() or None,
                                vendor_address=(
                                    vendor_address.strip() or None
                                ),
                                invoice_number=(
                                    invoice_number.strip() or None
                                ),
                                invoice_date=(
                                    invoice_date.strip() or None
                                ),
                                due_date=due_date.strip() or None,
                                purchase_order_number=(
                                    purchase_order.strip() or None
                                ),
                                currency=(
                                    currency.strip().upper() or None
                                ),
                                subtotal=subtotal,
                                tax_amount=tax,
                                discount=discount,
                                shipping=shipping,
                                total=total,
                                line_items=corrected_items,
                                evidence=original.evidence,
                                extraction_warnings=(
                                    original.extraction_warnings
                                )
                            )

                            
                            if not reviewer.strip():
                                st.error(
                                    "Reviewer name is required."
                                )
                                st.stop()

                            if not correction_reason.strip():
                                st.error(
                                    "Correction reason is required."
                                )
                                st.stop()

                            corrected_result = combined_validation(
                                corrected,
                                file_bytes
                            )

                            changes_recorded = log_corrections(
                                previous_invoice=invoice,
                                corrected_invoice=corrected,
                                file_bytes=file_bytes,
                                filename=uploaded_file.name,
                                reviewer=reviewer,
                                reason=correction_reason
                            )

                            st.session_state.invoice = corrected

                            st.session_state.validation = (
                                corrected_result
                            )

                            st.rerun()

                        except Exception:

                            st.error(
                                "Unable to apply corrections. "
                                "Check the entered values."
                            )


            # --------------------------------------
            # Human review and recording
            # --------------------------------------

            st.divider()

            st.subheader("Review Decision")

            if st.session_state.saved:

                st.success(
                    "This invoice has been recorded."
                )

            elif result.status == "VALIDATION_FAILED":

                st.error(
                    "Recording is blocked until "
                    "validation errors are resolved."
                )

            else:

                reviewed = st.checkbox(
                    "I have checked the extracted information "
                    "against the original invoice.",
                    key=f"reviewed_{edit_key}"
                )

                if result.status == "REVIEW_REQUIRED":

                    st.warning(
                        "Unresolved warnings will remain "
                        "attached to the invoice status."
                    )

                if st.button(
                    "Record Reviewed Invoice",
                    type="primary",
                    disabled=not reviewed
                ):

                    try:

                        latest_result = combined_validation(
                            invoice,
                            file_bytes
                        )

                        if latest_result.status == "VALIDATION_FAILED":

                            st.session_state.validation = (
                                latest_result
                            )

                            st.rerun()

                        record_id = save_invoice(
                            invoice,
                            file_bytes,
                            uploaded_file.name,
                            latest_result.status
                        )

                        st.session_state.saved = True

                        st.success(
                            f"Invoice recorded successfully. "
                            f"Record ID: {record_id}"
                        )

                    except sqlite3.IntegrityError:

                        st.error(
                            "This file already exists "
                            "in the invoice history."
                        )

                    except Exception:

                        st.error(
                            "Unable to save the invoice."
                        )

            st.download_button(
                "Download Extracted JSON",
                data=invoice.model_dump_json(indent=2),
                file_name="extracted_invoice.json",
                mime="application/json"
            )


# --------------------------------------------------
# Invoice history
# --------------------------------------------------

elif section == "Invoice History":

    st.subheader("Recorded Invoice History")

    history = get_invoice_history()

    if history:

        dataframe = pd.DataFrame(history)

        st.metric(
            "Total Recorded Invoices",
            len(dataframe)
        )

        st.dataframe(
            dataframe,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "Download Invoice History",
            data=dataframe.to_csv(index=False),
            file_name="invoice_history.csv",
            mime="text/csv"
        )

    else:

        st.info(
            "No invoices have been recorded yet."
        )


# --------------------------------------------------
# About
# --------------------------------------------------

elif section == "Audit History":

    st.subheader("Human Correction Audit History")

    st.caption(
        "Persistent record of changes made "
        "during human invoice review."
    )

    audit_records = get_audit_history()

    if audit_records:

        audit_df = pd.DataFrame(audit_records)

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Total Field Changes",
            len(audit_df)
        )

        c2.metric(
            "Invoice Numbers",
            audit_df["invoice_number"].nunique()
        )

        c3.metric(
            "Reported Reviewers",
            audit_df["reviewer"].nunique()
        )

        st.dataframe(
            audit_df,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "Download Audit History",
            data=audit_df.to_csv(index=False),
            file_name="audit_history.csv",
            mime="text/csv"
        )

    else:

        st.info(
            "No human corrections have "
            "been recorded yet."
        )



elif section == "About":

    st.subheader("About InvoiceGuard")

    st.markdown("""
    InvoiceGuard is a prototype designed to assist
    council staff in reviewing incoming invoices.

    ### Core capabilities

    - AI-powered invoice extraction
    - PDF and scanned image support
    - Independent financial validation
    - Three-level duplicate detection
    - Original document preview
    - Human correction and review
    - Persistent local invoice history

    ### Technology stack

    - Python
    - Streamlit
    - Google Gemini
    - Pydantic
    - SQLite
    - PyMuPDF

    ### Important limitations

    - AI extraction can contain errors.
    - Duplicate flags require human investigation.
    - The prototype is not connected to a payment system.
    - Automated checks do not constitute payment approval.
    - Real council documents require appropriate
      data protection authorization.
    """)
