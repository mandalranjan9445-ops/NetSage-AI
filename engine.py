import os
import json
import csv
from pathlib import Path

from google import genai
from dotenv import load_dotenv
from checker import check_text

load_dotenv()

BASE = Path(__file__).resolve().parent.parent
PROMPT_PATH = BASE / "prompts" / "diagnose_prompt.md"
CASES_PATH = BASE / "data" / "cases.csv"

API_KEY = os.environ.get("GEMINI_API_KEY")
MOCK_MODE = not API_KEY
client = genai.Client(api_key=API_KEY) if API_KEY else None

RULE_FIX = {
    "interface_admin_down": ["configure terminal", "interface <name>", "no shutdown"],
    "duplicate_ip": ["identify the conflicting host", "reassign one host to a unique IP address"],
    "subnet_mask_mismatch": ["set matching subnet mask on host and gateway"],
    "missing_dhcp_pool": ["configure terminal", "ip dhcp pool <name>", "network <subnet> <mask>"],
    "missing_ip_helper": ["configure terminal", "interface <name>", "ip helper-address <dhcp-server>"],
    "acl_deny_all": ["review access-list", "add required permit statements above the deny"],
    "nat_overload_missing": ["configure terminal", "ip nat inside source list 1 interface <wan-if> overload"],
    "trunk_mode_on_access_port": ["configure terminal", "interface <name>", "switchport mode access", "switchport access vlan <id>"],
    "wlan_disabled": ["enable the WLAN on the controller"],
    "encapsulation_mismatch": ["match encapsulation type on both ends of the serial link"],
}


def load_prompt_template():
    return PROMPT_PATH.read_text()


def build_prompt(case):
    template = load_prompt_template()
    return template.replace("{{symptom}}", case["symptom"]) \
        .replace("{{topology_note}}", case["topology_note"]) \
        .replace("{{show_outputs}}", case["show_outputs"])


def diagnose_with_mock(case):
    return {
        "root_cause": f"[MOCK] likely {case['expected_fault']}",
        "osi_layer": case.get("osi_layer", "unknown"),
        "confidence": "medium",
        "evidence": case["show_outputs"][:120],
        "next_command": "show running-config",
        "fix_steps": ["this is placeholder output, connect a real API key for actual AI reasoning"],
    }


def diagnose_with_llm(case):
    if MOCK_MODE:
        return diagnose_with_mock(case)
    prompt = build_prompt(case)
    response = client.models.generate_content(
        model="gemini-3.6-flash",
        contents=prompt,
    )
    text = response.text.strip()
    text = text.replace("```json", "").replace("```", "").strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {
            "root_cause": "unparseable model output",
            "osi_layer": "unknown",
            "confidence": "low",
            "evidence": text[:300],
            "next_command": "",
            "fix_steps": [],
        }


def diagnose_with_rules(case, findings):
    rule = findings[0]["rule"]
    return {
        "root_cause": rule.replace("_", " "),
        "osi_layer": case.get("osi_layer", "unknown"),
        "confidence": "high",
        "evidence": findings[0]["match"],
        "next_command": "show running-config",
        "fix_steps": RULE_FIX.get(rule, ["manual review required"]),
    }


def diagnose_case(case):
    findings = check_text(case["show_outputs"])
    if findings:
        result = diagnose_with_rules(case, findings)
        result["source"] = "rule_checker"
    else:
        result = diagnose_with_llm(case)
        result["source"] = "llm"
    result["case_id"] = case["case_id"]
    return result


def load_cases():
    with open(CASES_PATH, newline="") as f:
        return list(csv.DictReader(f))


if __name__ == "__main__":
    cases = load_cases()
    for case in cases:
        result = diagnose_case(case)
        print(json.dumps(result, indent=2))
