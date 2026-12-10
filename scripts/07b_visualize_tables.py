"""Flat CSVs for the Visualize web app (manual step 7). results/visualize_table.csv (eval rows) is written by
09_eval.py; this writes the training-set coverage table: one row per training deduction.

Run: python scripts/07b_visualize_tables.py  -> results/visualize_train.csv
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "visualize_train.csv"
COLS = ["dataset", "case_id", "policy_id", "language", "diagnosis", "line_id", "error_type", "gold_verdict",
        "amount_deducted", "gold_recoverable", "case_has_regulatory_note", "hospital_differential_billing"]


def main():
    n = 0
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for name, path in (("v1 training set", "data/synthetic/train.jsonl"),
                           ("v2 extra award-style cases", "data/synthetic/train_award.jsonl")):
            for line in (ROOT / path).open():
                c = json.loads(line)
                sd = {d["line_id"]: d for d in c["settlement"]["deductions"]}
                for g in c["gold"]["deductions"]:
                    s = sd.get(g["line_id"], {})
                    w.writerow({"dataset": name, "case_id": c["case_id"], "policy_id": c["policy_id"],
                                "language": c["language"], "diagnosis": c["bill"].get("diagnosis"),
                                "line_id": g["line_id"], "error_type": g.get("error_type") or s.get("error_type"),
                                "gold_verdict": g.get("verdict"), "amount_deducted": s.get("amount"),
                                "gold_recoverable": g.get("recoverable_amount"),
                                "case_has_regulatory_note": bool(c["gold"].get("regulatory_notes")),
                                "hospital_differential_billing": c.get("hospital_differential_billing")})
                    n += 1
    print(f"wrote {OUT.relative_to(ROOT)}: {n} rows")


if __name__ == "__main__":
    main()
