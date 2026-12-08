# NetSage AI

AI-assisted troubleshooting helper for Packet Tracer lab cases, with a human review gate before any fix is accepted.

## Setup

pip install -r requirements.txt

Create a .env file in the project root with:
GEMINI_API_KEY=your_key_here

Get a free key at aistudio.google.com/apikey

## Run the rule checker only

python src/checker.py

## Run the full pipeline on all cases from the terminal

python src/engine.py

## Run the dashboard

streamlit run src/app.py

## Files

- data/cases.csv - 30 lab troubleshooting cases
- prompts/diagnose_prompt.md - prompt template with few-shot examples
- src/checker.py - deterministic rule checks
- src/engine.py - combines checker output with AI diagnosis
- src/app.py - Streamlit review dashboard
- docs/model_audit_log.md - log of AI answers a human corrected or rejected
