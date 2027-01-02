from pathlib import Path
import json
import sys

path = Path(__file__).resolve().parents[1] / "docs" / "1.7-release-gate.json"
if not path.is_file():
    raise SystemExit("Missing docs/1.7-release-gate.json")
gate = json.loads(path.read_text(encoding="utf-8"))
checks = gate.get("checks")
if gate.get("version") != "1.7.0" or gate.get("status") != "approved" or not isinstance(checks, dict):
    raise SystemExit("1.7.0 production release is blocked: the distribution audit gate is not approved.")
pending = [name for name, status in checks.items() if status != "approved"]
if not checks or pending:
    raise SystemExit("1.7.0 production release is blocked; pending checks: " + ", ".join(pending or ["missing checks"]))
print("PASS: all 1.7.0 distribution audit checks are approved.")
