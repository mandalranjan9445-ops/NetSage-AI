import re
import csv
import sys
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "cases.csv"

RULES = [
    ("interface_admin_down", re.compile(r"(\S+) is administratively down", re.IGNORECASE)),
    ("duplicate_ip", re.compile(r"[Dd]uplicate IP address", re.IGNORECASE)),
    ("subnet_mask_mismatch", re.compile(r"Subnet Mask:\s*(255\.\d+\.\d+\.\d+).*mask\s*(255\.\d+\.\d+\.\d+)", re.IGNORECASE | re.DOTALL)),
    ("missing_dhcp_pool", re.compile(r"No pool bound", re.IGNORECASE)),
    ("missing_ip_helper", re.compile(r"ip helper-address command not found", re.IGNORECASE)),
    ("acl_deny_all", re.compile(r"deny ip any any", re.IGNORECASE)),
    ("nat_overload_missing", re.compile(r"overload command missing", re.IGNORECASE)),
    ("trunk_mode_on_access_port", re.compile(r"switchport mode trunk", re.IGNORECASE)),
    ("wlan_disabled", re.compile(r"Status:\s*Disabled", re.IGNORECASE)),
    ("encapsulation_mismatch", re.compile(r"other side encapsulation", re.IGNORECASE)),
]


def check_text(show_outputs):
    hits = []
    for name, pattern in RULES:
        m = pattern.search(show_outputs)
        if m:
            hits.append({"rule": name, "match": m.group(0)})
    return hits


def check_case(row):
    hits = check_text(row["show_outputs"])
    status = "ERRORS_DETECTED" if hits else "NO_DETERMINISTIC_MATCH"
    return {"case_id": row["case_id"], "status": status, "findings": hits}


def run_all(path=DATA_PATH):
    results = []
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            results.append(check_case(row))
    return results


if __name__ == "__main__":
    results = run_all()
    detected = 0
    for r in results:
        print(r["case_id"], r["status"])
        for finding in r["findings"]:
            print("   ", finding["rule"], "->", finding["match"])
        if r["status"] == "ERRORS_DETECTED":
            detected += 1
    print(f"\n{detected}/{len(results)} cases flagged by deterministic rules")
