import json
import datetime
from pathlib import Path

import streamlit as st
from engine import load_cases, diagnose_case

BASE = Path(__file__).resolve().parent.parent
LOG_PATH = BASE / "docs" / "model_audit_log.md"

st.set_page_config(page_title="NetSage AI", layout="wide")
st.title("NetSage AI - Operations Dashboard")

cases = load_cases()
case_ids = [c["case_id"] for c in cases]
selected_id = st.selectbox("Select case", case_ids)
case = next(c for c in cases if c["case_id"] == selected_id)

st.subheader("Symptom")
st.write(case["symptom"])
st.subheader("Topology note")
st.write(case["topology_note"])
st.subheader("Show output")
st.code(case["show_outputs"])

if st.button("Run diagnosis"):
    with st.spinner("Running deterministic checks and AI reasoning..."):
        result = diagnose_case(case)
    st.session_state["result"] = result

if "result" in st.session_state:
    result = st.session_state["result"]
    st.subheader("Diagnosis")
    st.write(f"Source: {result['source']}")
    st.write(f"Root cause: {result['root_cause']}")
    st.write(f"OSI layer: {result['osi_layer']}")
    st.write(f"Confidence: {result['confidence']}")
    st.write(f"Evidence: {result['evidence']}")
    st.write(f"Next command: {result['next_command']}")
    st.write("Fix steps:")
    for step in result["fix_steps"]:
        st.write(f"- {step}")

    edited_fix = st.text_area("Edit fix steps if needed", "\n".join(result["fix_steps"]))

    col1, col2, col3 = st.columns(3)
    decision = None
    if col1.button("Approve & Deploy"):
        decision = "Accepted"
    if col2.button("Edit Commands"):
        decision = "Edited"
    if col3.button("Reject"):
        decision = "Rejected"

    if decision:
        entry = (
            f"\n### {case['case_id']} - {decision}\n"
            f"- Timestamp: {datetime.datetime.now().isoformat()}\n"
            f"- Source: {result['source']}\n"
            f"- AI root cause: {result['root_cause']}\n"
            f"- Expected fault: {case['expected_fault']}\n"
            f"- Reviewer notes: {edited_fix if decision != 'Accepted' else 'matches expected diagnosis'}\n"
        )
        with open(LOG_PATH, "a") as f:
            f.write(entry)
        st.success(f"Logged as {decision}")
