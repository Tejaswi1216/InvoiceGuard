# The Invoice That Almost Got Paid: Jaddu Tejaswi Ratna Satya Lakshmi

**InvoiceGuard — AI-assisted invoice verification and duplicate detection**

## Live Application

**Live Demo:** [Launch InvoiceGuard](https://invoiceguard-tejaswi.streamlit.app)

**GitHub Repository:** [InvoiceGuard Source Code](https://github.com/Tejaswi1216/InvoiceGuard)

InvoiceGuard is deployed on Streamlit Community Cloud. Evaluators can test the application using the synthetic invoices provided in the `sample_invoices` directory without installing any software locally.

**Note:** This is a demonstration prototype. Please use synthetic invoices only. Cloud database storage may reset during application restarts, and the application does not authorize or execute payments.

InvoiceGuard is a web-based decision-support application designed to help council staff extract, verify and review invoices before payment authorization.

## The problem, in my words

Councils receive invoices in multiple formats, including digital PDFs and scanned documents. Manually extracting and checking invoice information can be time-consuming and vulnerable to human error.

A particularly serious risk is paying the same invoice twice, especially when it is submitted in different document formats.

I built InvoiceGuard to address three main problems:

- Manual extraction of invoice information.
- Incorrect or incomplete financial information.
- Duplicate and potentially duplicate invoices.

Rather than allowing AI to make financial decisions, the application combines AI-assisted extraction with deterministic validation, duplicate detection and human review.

The objective is not to automate payments, but to help council staff make safer and more informed decisions.

## Questions I asked (and the answers), and questions I'd still ask

During development, I considered the following questions. The answers represent my working assumptions rather than confirmed stakeholder responses.

| Question | Working answer |
|---|---|
| How can identical invoices be detected? | SHA-256 file hashing. |
| What if the same invoice is submitted in another format? | Compare normalized vendor names and invoice numbers. |
| What if invoice numbers differ but financial information matches? | Flag the invoice for human review. |
| Should AI authorize payments? | No. Final authorization must remain with humans. |
| What happens when extraction is incorrect? | Allow human corrections and rerun validation. |
| How can corrections remain traceable? | Store previous values, updated values, reviewer names, reasons and timestamps. |
| Can manual corrections remove duplicate findings? | Check both original and corrected invoice information. |

Before production deployment, I would still ask:

- Which accounting system does the council currently use?
- Is there an authoritative supplier identification system?
- Which invoice fields are mandatory under council policy?
- How are credit notes, recurring invoices and partial payments handled?
- Who is authorized to review, correct and approve invoices?
- Can council invoice data be processed by an external AI provider?
- What are the council's security, retention and audit requirements?
- How should disputed duplicate findings be resolved?

Further details are available in [Questions and Assumptions](docs/questions_and_assumptions.md).

## Assumptions I made

- GBP is the expected currency.
- Supported document formats are PDF, PNG, JPG and JPEG.
- The maximum upload size is 10 MB.
- Vendor name, invoice number, invoice date, currency, subtotal and total are required.
- Financial calculations use a monetary comparison tolerance of 0.01.
- Matching normalized vendor names and invoice numbers indicate a strong duplicate risk.
- Matching vendor, invoice date, currency and total indicate a potential duplicate.
- Duplicate detection operates against previously recorded invoices in the local database.
- SQLite is sufficient for the prototype.
- Reviewer identities are self-reported.
- Only synthetic invoices are used for testing.
- Passing automated checks does not constitute payment authorization.

## What I built and how to run it

### Main features

- AI-powered extraction from PDFs and scanned invoices.
- Structured extraction of vendor information, invoice numbers, dates, line items and financial totals.
- Original document preview for human verification.
- AI-generated source evidence and extraction warnings.
- Deterministic financial validation.
- Three levels of duplicate detection.
- Human correction and automatic revalidation.
- Protection against removing original duplicate findings through manual corrections.
- Persistent invoice history.
- Persistent human correction audit trail.
- JSON and CSV exports.
- Automated unit tests.

### System architecture

```mermaid
flowchart TD
    A[Upload Invoice] --> B[Gemini AI Extraction]
    B --> C[Structured Pydantic Schema]
    C --> D[Financial Validation]
    C --> E[Duplicate Detection]
    F[(SQLite Database)] --> E
    D --> G[Validation Result]
    E --> G
    G --> H[Human Review]
    H --> I[Manual Corrections]
    I --> J[Audit Logging]
    J --> F
    I --> D
    I --> E
    H --> K[Record Reviewed Invoice]
    K --> F
```

### Validation outcomes

| Status | Meaning |
|---|---|
| CHECKS_PASSED | No problems were identified by the implemented automated checks. Human authorization is still required. |
| REVIEW_REQUIRED | Potential problems or uncertainties require human attention. |
| VALIDATION_FAILED | A blocking validation error was identified. Invoice recording is prevented. |

### Duplicate detection

InvoiceGuard implements three complementary duplicate checks:

1. **Exact duplicate:** Identical SHA-256 document hash.
2. **Cross-format duplicate:** Matching normalized vendor name and invoice number.
3. **Potential duplicate:** Matching vendor, invoice date, currency and total, without an exact invoice identity match.

Original and manually corrected invoice information are both checked to prevent previously detected duplicate findings from being silently removed.

### Technology stack

| Technology | Purpose |
|---|---|
| Python | Application development |
| Streamlit | Interactive web interface |
| Gemini 3.5 Flash-Lite | Multimodal invoice extraction |
| Pydantic | Structured data validation |
| PyMuPDF | PDF document processing |
| Pillow | Image processing |
| SQLite | Persistent invoice and audit storage |
| Pandas | Data presentation and exports |
| Pytest | Automated testing |

### Project structure

```text
InvoiceGuard/
├── app.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
├── .streamlit/
│   └── config.toml
├── src/
│   ├── __init__.py
│   ├── extractor.py
│   ├── schemas.py
│   ├── validator.py
│   └── database.py
├── tests/
│   ├── test_validator.py
│   └── test_database.py
├── sample_invoices/
├── docs/
│   ├── questions_and_assumptions.md
│   └── verification_log.md
├── generate_sample_invoices.py
└── generate_test_invoices.py
```

### Installation

Python 3.11.5 was used during development and testing.

Clone this repository and open the project directory.

Create a virtual environment:

```bash
python -m venv .venv
```

Activate the environment on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

For macOS or Linux:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

### Configure the Gemini API

Create a `.env` file using `.env.example` as a reference.

```env
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
```

A Gemini API key can be obtained through [Google AI Studio](https://aistudio.google.com/apikey).

The configured model must be available to the user's API account.

Never commit API keys or the `.env` file to GitHub.

### Run the application

```bash
python -m streamlit run app.py
```

Open:

http://localhost:8501

The local SQLite database is initialized automatically.

### Try the application

1. Upload `sample_invoices/01_clean_invoice.pdf`.
2. Click Extract and Verify Invoice.
3. Compare extracted information with the original document.
4. Review the validation results.
5. Record the reviewed invoice.
6. Upload `sample_invoices/02_duplicate_scan.png`.
7. Observe the cross-format duplicate detection.
8. Explore Invoice History and Audit History.

For privacy reasons, use the provided synthetic invoices rather than confidential financial documents.

## How I checked it works

### Manual verification

Eight distinct synthetic invoice files were tested across nine initial verification scenarios.

| Scenario | Expected outcome | Observed outcome |
|---|---|---|
| Clean invoice | CHECKS_PASSED | PASS |
| Exact duplicate | VALIDATION_FAILED | PASS |
| Cross-format duplicate | VALIDATION_FAILED | PASS |
| Incorrect invoice total | VALIDATION_FAILED | PASS |
| Missing invoice number | VALIDATION_FAILED | PASS |
| Scanned invoice | CHECKS_PASSED | PASS |
| Blurry and rotated invoice | CHECKS_PASSED | PASS |
| Potential duplicate | REVIEW_REQUIRED | PASS |
| Multipage invoice | CHECKS_PASSED | PASS |

Additional manual testing verified human corrections, financial revalidation, audit persistence after restarting the application and retention of duplicate errors after manual invoice identity changes.

### Automated testing

Run:

```bash
python -m pytest tests/ -v
```

Actual test results:

| Test category | Passed | Failed |
|---|---:|---:|
| Financial validation | 10 | 0 |
| Database and audit logging | 12 | 0 |
| Total | 22 | 0 |

Combined execution result:

```text
22 passed in 0.47s
```

All 22 defined automated tests passed.

These tests do not require Gemini API calls and use isolated temporary databases where applicable.

### Problems encountered

- The initially selected Gemini model was unavailable to the API account. I switched to an available model.
- A temporary API 503 error occurred. Extraction succeeded after retrying.
- SQLite connections initially prevented temporary database cleanup on Windows. Explicit connection closure resolved the issue.
- The upload interface and backend initially displayed different file-size limits. Streamlit was configured with a 10 MB limit.
- Manual identity corrections could potentially remove duplicate findings. I added checks against both original and corrected invoice information.
- The degraded invoice did not generate an AI uncertainty warning, demonstrating that AI warnings cannot replace human document review.

All nine initial manual scenarios produced their expected validation outcomes. However, this does not establish 100% extraction accuracy.

The complete testing record is available in [Verification Log](docs/verification_log.md).

## How I used AI tools

I used ChatGPT as a development assistant throughout the challenge.

AI assistance included:

- Understanding and decomposing the challenge requirements.
- Exploring architecture and implementation options.
- Generating and refining application code.
- Designing extraction prompts and structured schemas.
- Debugging implementation and environment issues.
- Generating synthetic test documents and automated test cases.
- Preparing technical documentation.

Gemini is also used within the application itself for structured invoice extraction.

I executed the application locally, tested the invoice workflows, ran the automated tests and reviewed the resulting outputs.

The reported test results are based on actual executions rather than AI-generated performance estimates.

AI-generated code and extracted information can contain errors. I remain responsible for reviewing the implementation, understanding its behaviour and communicating its limitations.

## What I'd do next with more time

- Integrate with council accounting and purchase-order systems.
- Introduce authenticated reviewer accounts and role-based permissions.
- Implement a controlled approval and escalation workflow.
- Add authoritative supplier identification.
- Improve duplicate detection using supplier aliases and document similarity.
- Implement stronger database transaction protection for concurrent submissions.
- Introduce tamper-resistant audit records.
- Add field-level extraction accuracy evaluation using a larger annotated invoice dataset.
- Improve extraction uncertainty detection.
- Introduce API retry and fallback strategies.
- Support additional accounting conventions, currencies and credit notes.
- Conduct privacy and security assessments before processing real council documents.

InvoiceGuard is a functional decision-support prototype, not a production-certified financial processing system.

## Demo:[ DEMO_VIDEO_LINK](https://drive.google.com/file/d/1RAFy-nwJwa2_rvY3I1e05ZKFqGfg3Zay/view?usp=sharing)

A 5–10 minute demonstration will cover:

- Uploading and extracting a valid invoice.
- Reviewing extracted information against the original document.
- Detecting exact and cross-format duplicates.
- Identifying incorrect financial totals.
- Correcting extracted information.
- Reviewing persistent audit records.
- Demonstrating automated test results.

The demonstration uses synthetic invoices only.
