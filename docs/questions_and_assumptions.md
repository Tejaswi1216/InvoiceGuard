# InvoiceGuard — Questions and Assumptions

## 1. Understanding the Problem

The council receives invoices in different document formats, including PDFs and scanned images. Manual invoice processing creates opportunities for data-entry errors, incorrect financial calculations and duplicate payments.

The objective of InvoiceGuard is to assist council staff by extracting invoice information, identifying potential problems and supporting informed human review before payment authorization.

The application is designed to support human decision-making rather than replace it.

## 2. Questions Considered During Development

The following questions informed the implementation. The working answers are design decisions and assumptions, not confirmed responses from council representatives.

| Question | Working answer |
|---|---|
| What information should be extracted? | Vendor details, invoice number, dates, purchase order number, currency, line items, subtotal, tax, discounts, shipping and total. |
| Which document formats should be supported? | PDF, PNG, JPG and JPEG. |
| What constitutes an exact duplicate? | A document with the same SHA-256 file hash as a previously recorded invoice. |
| How should duplicates in different file formats be identified? | Compare normalized vendor names and invoice numbers. |
| What if invoice numbers differ but other financial details match? | Flag matching vendor, invoice date, currency and total for human review. |
| Should AI decide whether an invoice can be paid? | No. AI performs extraction, while deterministic rules identify validation problems. Final authorization remains with humans. |
| What happens when information is missing? | Missing required information blocks recording. Other uncertainties generate review warnings. |
| Can extracted information be corrected? | Yes. Reviewers can modify extracted values and rerun validation. |
| Should corrections be recorded? | Yes. Previous values, updated values, reviewer names, reasons and timestamps are stored. |
| Can manual corrections remove duplicate findings? | Original and corrected invoice information are both checked to retain previously identified duplicate risks. |
| How should historical records be stored? | SQLite provides lightweight persistent storage for the prototype. |

## 3. Assumptions Made

### A01 — Currency

GBP is treated as the expected currency for the prototype. Other currencies are flagged for human review.

### A02 — Document Formats

Invoices are supplied as PDFs or supported image files, with a maximum upload size of 10 MB.

### A03 — Required Information

Vendor name, invoice number, invoice date, currency, subtotal and total are treated as required fields.

### A04 — Financial Validation

The expected invoice total is calculated as:

Total = Subtotal + Tax + Shipping − Discount

A tolerance of GBP 0.01 is used for monetary comparisons.

This simplified calculation may not cover every supplier-specific accounting convention.

### A05 — Duplicate Identification

The combination of normalized vendor name and invoice number is treated as a strong duplicate indicator.

Matching vendor, invoice date, currency and total without a matching invoice number is treated as a potential duplicate requiring human review.

### A06 — Human Authorization

Passing automated checks does not constitute payment approval.

InvoiceGuard does not execute payments or replace the council's financial authorization process.

### A07 — Data Privacy

Only synthetic invoice documents are used for development and testing.

Real council invoices should not be transmitted to an external AI provider without appropriate organizational approval, privacy assessment and data-processing arrangements.

### A08 — Database Scope

SQLite is sufficient for demonstrating persistent invoice history and audit logging within a small prototype.

A production deployment would require stronger access controls, concurrency management and database administration.

### A09 — Reviewer Identity

Reviewer names are self-reported in the current implementation. Authentication and role-based authorization are outside the current prototype scope.

### A10 — AI Extraction Reliability

AI extraction may produce incorrect, incomplete or misleading information.

The original document remains available for human comparison. AI-generated evidence and warnings are treated as supporting information rather than independently verified facts.

### A11 — Existing Invoice History

Duplicate detection operates against invoices already recorded in the application's local database.

The prototype does not have access to historical council payment records or external accounting systems.

## 4. Questions I Would Still Ask the Council

Before deploying InvoiceGuard in a real financial environment, I would seek clarification on the following:

| Question | Why it matters |
|---|---|
| What accounting or ERP system is currently used? | Determines integration requirements and access to historical invoices. |
| Is there an authoritative supplier identification system? | Improves duplicate detection beyond vendor-name matching. |
| How are invoice numbers reused across financial years or supplier accounts? | Helps reduce false duplicate findings. |
| Which invoice fields are legally or operationally mandatory? | Ensures validation rules reflect council policies. |
| Are purchase orders required for every invoice? | Enables purchase-order matching and additional validation. |
| How are credit notes, partial payments and recurring invoices handled? | Prevents legitimate transactions from being incorrectly flagged. |
| Which tax rates, currencies and rounding conventions are accepted? | Improves financial validation accuracy. |
| Who can correct, review and authorize invoices? | Establishes appropriate roles and approval permissions. |
| How should disputed duplicate findings be resolved? | Supports a controlled escalation and exception-handling process. |
| Can external AI services process council invoice data? | Determines privacy, security and compliance requirements. |
| What are the document retention and audit requirements? | Defines storage, deletion and audit protection policies. |
| How many invoices are processed daily? | Determines scalability and performance requirements. |
| What level of extraction accuracy is acceptable? | Establishes measurable acceptance criteria. |
| What should happen when the AI service is unavailable? | Defines fallback and business-continuity procedures. |

## 5. Technical Decisions and Trade-offs

| Decision | Reason | Limitation |
|---|---|---|
| Gemini multimodal extraction | Supports structured extraction from PDFs and images | External service dependency and possible extraction errors |
| Pydantic schemas | Provides structured and consistent invoice data | Schema validation does not guarantee factual accuracy |
| Deterministic financial validation | Independently checks arithmetic and required fields | Simplified rules may not cover every accounting scenario |
| SHA-256 hashing | Identifies identical uploaded files | Cannot independently detect visually equivalent documents |
| Normalized invoice identity | Supports duplicate detection across document formats | May produce false matches or miss supplier-name variations |
| Streamlit | Enables rapid development of an interactive prototype | Limited production-oriented access control in the current implementation |
| SQLite | Simple persistent local storage | Limited suitability for complex concurrent workflows |
| Human correction audit trail | Provides basic traceability | Not tamper-proof and reviewer identities are not authenticated |
| Pytest | Enables reproducible automated verification | Does not establish complete AI extraction accuracy |

## 6. Scope Boundaries

The current prototype does not provide:

- Actual payment execution or authorization.
- Integration with council accounting systems.
- Purchase-order reconciliation.
- Supplier identity verification.
- Authenticated user accounts and role-based access.
- Tamper-proof audit records.
- Comprehensive concurrent transaction protection.
- Guaranteed AI extraction accuracy.
- Production-level privacy and security certification.

## 7. Conclusion

InvoiceGuard prioritizes a conservative approach to invoice verification.

AI is used to reduce manual extraction effort, while deterministic validation, duplicate detection and human review provide additional safeguards.

The assumptions documented above would need to be confirmed with council stakeholders before the application could be considered suitable for production deployment.