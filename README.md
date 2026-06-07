# Sensitive Information Detection & Risk Assessment System

A Python Flask-based Data Loss Prevention (DLP) web application that detects PII, credentials, financial data, and government identifiers in uploaded documents.

---

## Features

- Upload PDF, DOCX, JPG, JPEG, PNG, and scanned documents
- Automatic text extraction (PyMuPDF, python-docx, EasyOCR)
- Sensitive data detection via 20+ regex patterns
- SpaCy Named Entity Recognition (persons, orgs, locations)
- Risk scoring and categorization (Low / Medium / High / Critical)
- Color-highlighted extracted text
- Auto-redaction of detected sensitive data
- PDF report download
- No database required — fully stateless

---

## Quick Setup

### 1. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate       # Linux / macOS
venv\Scripts\activate          # Windows
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Download SpaCy language model

```bash
python -m spacy download en_core_web_sm
```

### 4. Run the application

```bash
python app.py
```

Open your browser at: **http://localhost:5000**

---

## Project Structure

```
sensitive-info-detector/
├── app.py                  # Flask application entry point
├── requirements.txt        # Python dependencies
├── README.md
├── templates/
│   └── index.html          # Main UI template
├── static/
│   ├── css/
│   │   └── style.css       # Dark theme stylesheet
│   ├── js/
│   │   └── app.js          # Frontend logic
│   └── uploads/            # Temporary upload directory (auto-created)
└── utils/
    ├── __init__.py
    ├── extractor.py        # PDF / DOCX / Image text extraction
    ├── detector.py         # Regex detection + highlighting + redaction
    ├── ner.py              # SpaCy NER wrapper
    └── report_pdf.py       # PDF report generation with ReportLab
```

---

## Detection Categories

| Category | Examples | Risk Score |
|---|---|---|
| Personal Information | Email, Phone, DOB | 10–20 pts each |
| Government Identifiers | Aadhaar, PAN, Passport, DL, Voter ID | 35–50 pts each |
| Financial Information | Credit Card, Bank Account, IFSC, UPI | 25–60 pts each |
| Network Information | IP Address, URL | 10–20 pts each |
| Credentials | Password, API Key, AWS Key | 70 pts each |
| Business Information | Employee ID, Salary, Confidential Keywords | 25–40 pts each |

## Risk Levels

| Level | Score Range |
|---|---|
| Low | 0 – 50 |
| Medium | 51 – 150 |
| High | 151 – 300 |
| Critical | 301+ |

---

## Notes

- EasyOCR will download its model (~100 MB) on first use for image files.
- Files are deleted from disk immediately after processing — nothing is persisted.
- The `en_core_web_sm` SpaCy model must be downloaded before NER works.
- Tested with Python 3.10+
