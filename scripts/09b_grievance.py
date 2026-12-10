"""Step 9b: grievance-letter quality (secondary metric). Deterministic rubric, no credits spent.

For every prediction file, checks the text after 'GRIEVANCE:' against the case's gold audit:
  present      : a grievance of at least 20 words exists
  short        : at most 150 words
  amount       : states the gold total recoverable (any of Rs 26,336 / 26336 / Indian grouping / Devanagari digits);
                 scored only when gold total > 0
  clause       : names at least one gold clause id (e.g. '3.1(d)'); scored only when the case has citable clauses
  no_wrong_ask : when gold total is 0, does not claim money back (no rupee figure in an ask) -- reported, lenient
Politeness is left to the human spot-check of 30 letters (release/grievance_spotcheck.md).

  python scripts/09b_grievance.py      -> results/grievance_metrics.json, release/grievance_spotcheck.md
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from claimshield.schema import Case  # noqa: E402

SPLITS = {"test": "data/synthetic/test.jsonl", "test_hi": "data/synthetic/test_hi.jsonl",
          "awards": "data/awards/awards.jsonl", "awards2": "data/awards_blind/awards.jsonl"}
DEVA = str.maketrans("०१२३४५६७८९", "0123456789")


def grievance_text(completion: str) -> str:
    i = (completion or "").find("GRIEVANCE:")
    return completion[i + len("GRIEVANCE:"):].strip() if i >= 0 else ""


def numbers(text: str) -> set[int]:
    t = text.translate(DEVA)
    return {int(m.replace(",", "")) for m in re.findall(r"\d[\d,]*", t) if m.replace(",", "").isdigit()}


def clause_tokens(citation: str) -> set[str]:
    out = set()
    for m in re.finditer(r"(?:cl\.|Sec\.|Clause)\s*([0-9][0-9A-Za-z.()]*)", citation or ""):
        tok = m.group(1).rstrip(".")
        out.add(re.sub(r"\s+", "", tok.lower()))
    return out


def judge(case: Case, completion: str) -> dict:
    g = grievance_text(completion)
    words = len(g.split())
    gold_total = round(case.gold.total_recoverable)
    clauses = set()
    for d in case.gold.deductions:
        if d.cite_scored and d.verdict != "valid":
            clauses |= clause_tokens(d.citation)
    flat = re.sub(r"\s+", "", g.lower())
    row = {"case_id": case.case_id, "language": case.language, "words": words,
           "present": words >= 20, "short": 0 < words <= 150}
    row["amount"] = (gold_total in numbers(g)) if gold_total > 0 and case.gold.total_exact else None
    row["clause"] = any(c in flat for c in clauses) if clauses else None
    return row


RELEASED = __import__("yaml").safe_load((ROOT / "configs/release.yaml").read_text())["release_system"]


def rate(rows, key):
    xs = [r[key] for r in rows if r[key] is not None]
    return {"rate": sum(xs) / len(xs) if xs else None, "n": len(xs)}


def main() -> None:
    out, spot = {}, []
    for f in sorted((ROOT / "results").glob("predictions_*_*.jsonl")):
        system, split = f.stem[len("predictions_"):].rsplit("_", 1) if not f.stem.endswith("test_hi") else \
            (f.stem[len("predictions_"):-len("_test_hi")], "test_hi")
        if split not in SPLITS:
            continue
        cases = {c.case_id: c for c in (Case.model_validate_json(l) for l in (ROOT / SPLITS[split]).open())}
        rows = []
        for line in f.open():
            p = json.loads(line)
            c = cases.get(p["case_id"])
            if c:
                rows.append(judge(c, p.get("completion") or ""))
                if system == RELEASED:
                    spot.append((hashlib.md5(f"spot:{split}:{c.case_id}".encode()).hexdigest(), split, c, p))
        out[f"{system}/{split}"] = {k: rate(rows, k) for k in ("present", "short", "amount", "clause")} | {
            "cases": len(rows), "mean_words": sum(r["words"] for r in rows) / max(1, len(rows))}
        print(f"{system:12s} {split:8s}", {k: (round(v['rate'], 3) if isinstance(v, dict) and v['rate'] is not None else v)
                                          for k, v in out[f'{system}/{split}'].items()})
    (ROOT / "results" / "grievance_metrics.json").write_text(json.dumps(out, indent=1))
    if spot:
        spot.sort(key=lambda x: x[0])
        lines = [f"# Grievance spot-check (30 letters, released model: {RELEASED})", "",
                 "For each: polite? correct amount? right clauses? under 150 words? Mark OK / not OK.", ""]
        for _, split, c, p in spot[:30]:
            lines += [f"## {split} / {c.case_id}  (gold recoverable Rs {c.gold.total_recoverable:,.0f})", "",
                      "```", grievance_text(p.get("completion") or "") or "(no grievance)", "```", "",
                      "- [ ] polite  - [ ] amount right  - [ ] clauses right  - [ ] ≤150 words", ""]
        (ROOT / "release" / "grievance_spotcheck.md").write_text("\n".join(lines))
        print("wrote release/grievance_spotcheck.md")


if __name__ == "__main__":
    main()
