# InvoiceGuard — Verification Log

## 1. Testing Environment

- Operating system: Windows
- Python version: 3.11.5
- Application framework: Streamlit
- AI extraction model: Gemini 3.5 Flash-Lite
- Database: SQLite
- Automated testing framework: pytest 9.2.0
- Testing date: 11 December 2026
- Dataset: Synthetic invoice documents

Synthetic invoices were used to avoid exposing confidential financial information to an external AI service.

## 2. Verification Methodology

InvoiceGuard was evaluated using three complementary approaches:

- Manual document testing through the Streamlit interface.
- Comparison of extracted information and validation outcomes against known synthetic invoice values.
- Automated unit testing of financial validation, duplicate detection, database storage and audit logging.

## 3. Manual Invoice Verification

| ID | Test document | Scenario | Expected status | Observed status | Result |
|---|---|---|---|---|---|
| T01 | 01_clean_invoice.pdf | Valid invoice | CHECKS_PASSED | CHECKS_PASSED | PASS |
| T02 | 01_clean_invoice.pdf | Exact duplicate upload | VALIDATION_FAILED | VALIDATION_FAILED | PASS |
| T03 | 02_duplicate_scan.png | Same invoice in a different format | VALIDATION_FAILED | VALIDATION_FAILED | PASS |
| T04 | 03_incorrect_total.pdf | Incorrect printed total | VALIDATION_FAILED | VALIDATION_FAILED | PASS |
| T05 | 04_missing_number.pdf | Missing invoice number | VALIDATION_FAILED | VALIDATION_FAILED | PASS |
| T06 | 05_scanned_invoice.png | Scanned invoice | CHECKS_PASSED | CHECKS_PASSED | PASS |
| T07 | 06_blurry_rotated.png | Blurry and rotated invoice | CHECKS_PASSED | CHECKS_PASSED | PASS |
| T08 | 07_potential_duplicate.pdf | Matching vendor, date and amount with a different invoice number | REVIEW_REQUIRED | REVIEW_REQUIRED | PASS |
| T09 | 08_multipage_invoice.pdf | Multiple-page invoice | CHECKS_PASSED | CHECKS_PASSED | PASS |

## 4. Observed Invoice Values

| Test ID | Extracted total (GBP) | Line items | Check messages |
|---|---:|---:|---:|
| T01 | 1200 | 3 | 0 |
| T02 | 1200 | 3 | 1 |
| T03 | 1200 | 3 | 1 |
| T04 | 1500 | 1 | 2 |
| T05 | 240 | 1 | 2 |
| T06 | 480 | 2 | 0 |
| T07 | 600 | 2 | 0 |
| T08 | 1200 | 3 | 1 |
| T09 | 1200 | 4 | 0 |

Check messages include both deterministic validation findings and AI extraction warnings. Multiple messages may refer to the same underlying issue.

## 5. Detailed Verification Findings

### T01 — Clean Invoice

The extracted invoice information matched the known synthetic source values, including vendor, invoice number, dates, line items and financial totals.

The invoice was successfully recorded in the database as Record ID 1.

### T02 — Exact Duplicate

The same invoice was uploaded again.

SHA-256 file hashing identified the previously recorded document. The application blocked recording the duplicate.

### T03 — Cross-Format Duplicate

The original invoice was converted into a PNG image, resulting in a different file hash.

The application still identified the duplicate using the normalized vendor name and invoice number.

### T04 — Incorrect Invoice Total

The document contained:

- Subtotal: GBP 1000
- Tax: GBP 200
- Printed total: GBP 1500
- Calculated total: GBP 1200

The AI extracted the printed total rather than silently correcting it.

The deterministic validator identified a GBP 300 discrepancy and returned VALIDATION_FAILED.

### T05 — Missing Invoice Number

The source document intentionally omitted the invoice number.

The extraction and validation workflow identified the missing required field and blocked recording.

### T06 — Scanned Invoice

The application extracted information from a PNG invoice.

The observed total was GBP 480 with two line items. Automated validation checks passed.

### T07 — Blurry and Rotated Invoice

A synthetic invoice was degraded using image rotation, reduced contrast and Gaussian blur.

The observed total was GBP 600 with two line items. Automated checks passed.

However, the AI did not produce an uncertainty warning despite the intentionally degraded document. This demonstrates why the absence of an AI warning should not be interpreted as proof of extraction accuracy.

### T08 — Potential Duplicate

The invoice contained a different invoice number but shared the vendor, invoice date, currency and total of a previously recorded invoice.

The application returned REVIEW_REQUIRED rather than automatically classifying it as a confirmed duplicate.

### T09 — Multipage Invoice

The application extracted four line items distributed across two PDF pages.

The observed total was GBP 1200, and automated checks passed.

## 6. Human Correction and Audit Testing

| Test | Observed outcome | Result |
|---|---|---|
| Change a valid total from GBP 480 to GBP 580 | GBP 100 discrepancy detected | PASS |
| Restore the correct total of GBP 480 | Validation checks passed again | PASS |
| Record reviewer name and correction reason | Audit record created | PASS |
| Retrieve correction history | Previous and updated values available | PASS |
| Restart Streamlit | Audit records remained available | PASS |
| Change the invoice number of a detected duplicate | Original duplicate error retained | PASS |
| Attempt to proceed with a duplicate error | Recording remained blocked | PASS |

These modifications were deliberately simulated to test the correction workflow. They were not genuine AI extraction errors.

## 7. Automated Unit Testing

Command:

`python -m pytest tests/ -v`

| Test category | Executed | Passed | Failed |
|---|---:|---:|---:|
| Financial validation | 10 | 10 | 0 |
| Database and audit logging | 12 | 12 | 0 |
| Total | 22 | 22 | 0 |

Combined execution result:

`22 passed in 0.47s`

The automated tests use synthetic inputs and isolated temporary databases. They do not require Gemini API calls.

## 8. Problems Encountered and Resolutions

| Problem | Resolution |
|---|---|
| Initial Gemini model unavailable to the account | Selected an available model and verified API connectivity |
| Temporary Gemini API 503 error | Retried extraction successfully |
| SQLite connection prevented temporary database cleanup on Windows | Updated the connection context manager to explicitly close connections |
| Upload interface initially displayed a larger limit than the backend allowed | Configured Streamlit with a 10 MB upload limit |
| Manual identity corrections could potentially remove duplicate findings | Added duplicate checks against both original and corrected invoice information |
| Degraded invoice did not generate an uncertainty warning | Documented the limitation and retained human document review |

## Cloud Deployment Verification

**Testing date:** 11 December 2026

**Hosting platform:** Streamlit Community Cloud

**Live application:** https://invoiceguard-tejaswi.streamlit.app

**Repository:** https://github.com/Tejaswi1216/InvoiceGuard

Following successful local testing, InvoiceGuard was deployed to Streamlit Community Cloud and tested using synthetic invoice documents.

| Test | Expected behaviour | Observed result | Status |
|---|---|---|---|
| Clean PDF invoice | Extract GBP 1,200, three line items and zero risk flags | Expected values extracted | PASS |
| Cross-format duplicate invoice | Detect an existing invoice uploaded as a PNG image and block recording | Duplicate detected and recording blocked | PASS |
| Incorrect invoice total | Detect the GBP 300 discrepancy and block recording | Discrepancy detected and recording blocked | PASS |

### Deployment Findings

- The application successfully started in the cloud environment.
- Gemini API integration worked using securely configured Streamlit Secrets.
- PDF and image invoice processing worked in the deployed environment.
- Duplicate detection and arithmetic validation produced the expected outcomes.
- No API credentials were intentionally committed to the public repository.

### Verification Evidence and Limitations

The clean invoice extraction was verified through a screenshot. The duplicate and incorrect total outcomes were confirmed by the developer during manual testing.

Long-term database persistence across cloud restarts, concurrent user access, API rate limits and production security have not been fully tested.

The deployed application is a demonstration prototype intended for synthetic invoices only.

### Conclusion

Cloud testing demonstrated that the core invoice extraction, validation and duplicate detection workflow operates in both the local and deployed environments. These results support the feasibility of InvoiceGuard as a human-supervised invoice verification tool, rather than an autonomous payment approval system.
