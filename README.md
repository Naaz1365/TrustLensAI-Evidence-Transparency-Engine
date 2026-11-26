# TrustLens AI — Evidence Transparency Engine

A hackathon-ready educational prototype that extracts claim-like sentences, searches the public web for related results, surfaces source links and domain hints, and generates a transparent report with explicit uncertainty.

## Features
- Text and optional URL input
- Claim extraction
- Web search result discovery (DuckDuckGo HTML; network/provider availability can vary)
- Source-domain display and simple domain hints
- Claim-level result cards and keyword-overlap indicator
- Explicit uncertainty-first verdict (does not falsely claim fact verification)
- Downloadable JSON evidence report

## Run locally (Windows PowerShell)
```powershell
cd TrustLensAI
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```
Open the local URL printed by Streamlit (normally http://localhost:8501).

## Important limitations
This is a working prototype, not an authoritative fact checker. Search ranking is not proof. Domain hints are heuristic and do not establish credibility. Keyword overlap is not semantic entailment. The system intentionally returns `INSUFFICIENT EVIDENCE` or `REQUIRES HUMAN REVIEW` rather than inventing a true/false result. Verify claims against primary sources and human-reviewed evidence before relying on them.

## Suggested demo
Use a short, checkable public claim, analyze it, open the surfaced source links, then download the JSON report. Explain that TrustLens emphasizes traceability and uncertainty rather than unsupported binary verdicts.

## Project structure
- `app.py` — Streamlit application and analysis pipeline
- `requirements.txt` — dependencies
- `.env.example` — optional future API configuration
