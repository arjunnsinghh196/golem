"""Build the adjuster's review sheet from data/review/deadline-scenarios.yaml.

One row per deadline per scenario, with blank columns for the adjuster to mark it right or
wrong. Opens in Excel or Google Sheets.

    python -m golem.review_sheet
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import yaml

from golem.deadlines import Claim, compute

ENGINE = Path(__file__).resolve().parent.parent
SCENARIOS = ENGINE / "data" / "review" / "deadline-scenarios.yaml"
OUT = ENGINE / "data" / "review" / "deadline-review.csv"

STATUS = {
    "met": "met",
    "missed": "missed (done late)",
    "overdue": "overdue",
    "open": "open",
    "waiting": "not started",
    "not_applicable": "does not apply",
}


def _d(x) -> str:
    return f"{x:%a %d %b %Y}" if x else ""


def _inputs(s: dict) -> str:
    parts = [f"{k.replace('_', ' ')}: {_d(v)}" for k, v in (s.get("events") or {}).items()]
    parts += [k.replace("_", " ") for k, v in (s.get("flags") or {}).items() if v]
    if s.get("oir_extension_days"):
        parts.append(f"regulator extension: {s['oir_extension_days']} days")
    for m in s.get("mediation") or []:
        parts.append(f"mediation {_d(m.get('start'))} to {_d(m.get('end')) or 'ongoing'}")
    for r in s.get("info_requests") or []:
        parts.append(
            "info request sent " + _d(r.get("sent"))
            + (f", received by policyholder {_d(r['received_by_policyholder'])}"
               if r.get("received_by_policyholder") else "")
            + (f", info received {_d(r['info_received'])}" if r.get("info_received") else "")
        )
    return "; ".join(parts)


def rows() -> list[dict]:
    scenarios = yaml.safe_load(SCENARIOS.read_text(encoding="utf-8"))
    out = []
    for s in scenarios:
        events = s.get("events") or {}
        as_of = s.get("as_of") or min(events.values())
        claim = Claim.from_dict({**s, "id": f"S{s['n']}"})
        for d in compute(claim, as_of):
            if d.status == "waiting":
                continue  # nothing to check for deadlines that haven't started
            out.append({
                "Scenario": s["n"],
                "State": s["state"],
                "What it tests": s["what"],
                "Inputs": _inputs(s),
                "As of": _d(as_of),
                "Deadline": d.title,
                "Due (legal date)": _d(d.due),
                "Act by (safe date)": _d(d.act_by),
                "Status": STATUS[d.status] + (f", {d.late_by} day(s)" if d.late_by else ""),
                "Law": "; ".join(d.cites),
                "Golem's working": " ".join(d.adjustments),
                "Correct? (Y/N)": "",
                "Adjuster's note": "",
            })
    return out


def main() -> int:
    data = rows()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8-sig") as f:  # BOM so Excel reads UTF-8
        w = csv.DictWriter(f, fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)
    n = len({r["Scenario"] for r in data})
    print(f"Wrote {len(data)} rows from {n} scenarios to {OUT.relative_to(ENGINE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
