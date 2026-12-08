# CivicAI — PS-17 Citizen Grievance Classification & Smart Routing

A CPU-friendly, local-first hackathon prototype for citizen grievance intake, risk triage, smart routing, duplicate screening and SLA monitoring.

## 1. Official PS-17 alignment

| PS-17 requirement | Prototype implementation |
|---|---|
| Department + sub-category classification | `core/engine.py` transparent baseline |
| Urgency score | Critical / High / Medium / Low risk triage |
| Duplicate complaints | Character n-gram TF-IDF similarity screening |
| English + Telugu acknowledgement | Verified English and Telugu templates |
| SLA tracking dashboard | Risk-based prototype SLA windows and overdue indicator |
| Short/noisy/code-mixed text | Unicode-preserving normalization and bilingual keyword baseline |
| Explainable routing | Matched phrases displayed with the routing decision |
| Public dashboard privacy | Names and contact fields omitted from officer tables |
| Hotspot map + weekly report | Coordinate map and downloadable weekly summary |
| Real address lookup | User-triggered OpenStreetMap Nominatim lookup with 24-hour Streamlit cache |
| Live public context | Links to Kurnool CDMA, AP CDMA, APSDMA, IMD and data.gov.in |

## 2. Additional capabilities

- Citizen text complaint entry.
- Browser voice recording with transcript field.
- Photo/video evidence upload.
- Language preference list covering multiple Indian languages.
- Optional location coordinates.
- Risk-based officer queue and status updates.
- Anonymised CSV and weekly report export.

**Language support note:** Language selection and original-text preservation are implemented. The starter does not claim validated speech recognition or machine translation for every listed language. Telugu acknowledgement is provided as a fixed verified template; other language acknowledgements currently fall back to English. Add and test language-specific models/templates before claiming full multilingual support.

**Voice note:** The browser records audio. The initial project requires a transcript to run classification. Automatic offline speech-to-text is an optional integration and must be tested with each target language and noisy/code-mixed speech.

## 3. Setup in VS Code

Install Python 3.10 or 3.11. Open this folder in VS Code.

### Windows PowerShell

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

If PowerShell blocks activation, use Command Prompt:

```cmd
.venv\Scripts\activate.bat
pip install -r requirements.txt
streamlit run app.py
```

The application opens in your browser, usually at `http://localhost:8501`.

## 4. Run tests and generate sample data

```bash
python -m unittest discover -s tests -v
python data/generate_dataset.py
python train_model.py
```

The generated CSV is synthetic development data. Do not report its scores as real-world performance.

## 5. Project structure

```text
CivicAI_PS17/
├── app.py
├── core/
│   ├── db.py
│   └── engine.py
├── data/
│   └── generate_dataset.py
├── models/
├── tests/
│   └── test_engine.py
├── train_model.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## 6. Risk levels and prototype SLA

| Risk | Example | Prototype SLA |
|---|---|---:|
| Critical | exposed live wire, possible contaminated drinking water | 2 hours |
| High | deep pothole, overflowing drain | 12 hours |
| Medium | streetlight issue, routine service disruption | 48 hours |
| Low | routine information / maintenance request | 120 hours |

These are demonstration values only. Replace them with formally approved service-level rules from the relevant authority. Critical flags require human review and do not replace emergency services.

## 7. Dataset and model documentation

- `data/synthetic_grievances.csv`: generated locally by `data/generate_dataset.py`; synthetic, no external licence.
- CFPB Consumer Complaint Database: https://www.consumerfinance.gov/data-research/consumer-complaints/ — financial complaints, useful only for NLP pipeline experimentation, not civic-domain ground truth. Review its current terms before redistribution.
- Public 311 datasets vary by city and licence. Record the exact dataset URL, download date, licence and selected fields in your submission.
- Telugu-English examples should be collected or authored with consent, labelled by reviewers and documented separately.

## 8. Required evaluation for the final submission

Use a labelled, held-out test set. Report:
1. Routing macro-F1 across departments.
2. Duplicate-detection precision on manually labelled complaint pairs.
3. Average simulated resolution time.
4. Risk-classification confusion matrix and critical-case recall.
5. Speech recognition word error rate by language and noise condition, if ASR is added.

Compare the AI approach with a simple keyword / majority-class baseline. Never publish metrics from training data as test results.

## 9. Security and deployment limitations

This is a hackathon prototype, not a production government system. Before deployment add authentication, role-based permissions, encryption, audit logs, secure file handling, retention/deletion rules, consent notices, rate limits and security testing. Do not commit citizen data, uploads, API keys or model secrets to GitHub.


## 10. Real locations and trusted information

- Citizen address lookup uses OpenStreetMap Nominatim only after the user clicks **Find real map coordinates**. It is not an autocomplete service.
- The lookup is cached for 24 hours and uses an identifying User-Agent. Nominatim's public endpoint has strict usage limits (including a maximum of one request per second); this prototype is for low-volume demonstration only. See https://operations.osmfoundation.org/policies/nominatim/.
- Map pins are based on geocoded or citizen-provided coordinates. A pin is not proof that the reported incident exists; officials must verify it.
- The Live Local Context page links to the Kurnool CDMA municipal profile and grievance dashboard, AP CDMA grievance categories, APSDMA weather portal, IMD API reference and data.gov.in.
- Do not scrape private records or treat a public dashboard as an API. Obtain written/technical authorisation before integrating government case-management systems.
- Current weather or disaster warnings may provide context for flooding or storm-related complaints, but must not automatically confirm a complaint. Check the timestamp, district coverage and validity period of each official warning.
