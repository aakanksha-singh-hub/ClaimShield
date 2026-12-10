"""Split Insurance Ombudsman award compilations into single awards and shortlist
partial-settlement cases with head-wise deduction amounts.

Output stays in raw/awards/ (gitignored): award text contains personal data until
pseudonymised by awards/pseudonymise.py (hard rule 3).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TEXT = ROOT / "raw" / "text"
BOOKS = ["mediclaim_2015_apr_sep", "mediclaim_book17", "mediclaim_book18", "individual_mediclaim_gen"]
SPLIT = re.compile(r"(?im)^(?=.{0,40}(?:case\s*no\.?|complaint\s*no\.?|award\s*no\.?)|in the matter of\b)")
KEY = re.compile(r"(?i)room\s*rent|proportionat|non[- ]?payable|co-?pay|sub[- ]?limit|cataract|deduct|partial")
AMT = re.compile(r"(?i)(?:rs\.?|₹|inr)\s*[\d,]{3,}")
DECISION = re.compile(r"(?i)directed to pay|is directed|complaint is (?:allowed|dismissed)|partly allowed|"
                      r"award(?:ed)?|sustain|upheld|not tenable|justified")


def segments(book: str):
    t = (TEXT / f"{book}.txt").read_text()
    t = re.sub(r"=== PAGE \d+ ===\n", "", t)
    parts = SPLIT.split(t)
    for i, p in enumerate(parts):
        if len(p) > 1200:
            yield f"{book}#{i:04d}", p


def score(seg: str) -> dict:
    return {"keys": len(KEY.findall(seg)), "amounts": len(AMT.findall(seg)), "decision": bool(DECISION.search(seg)),
            "room": bool(re.search(r"(?i)room\s*rent", seg)), "prop": bool(re.search(r"(?i)proportionat", seg))}


def main():
    out = ROOT / "raw" / "awards" / "candidates.jsonl"
    n = k = 0
    with out.open("w") as f:
        for b in BOOKS:
            for sid, seg in segments(b):
                n += 1
                s = score(seg)
                if s["amounts"] >= 3 and s["decision"] and s["keys"] >= 3 and (s["room"] or s["prop"] or "partial" in seg.lower()):
                    k += 1
                    f.write(json.dumps({"seg_id": sid, **s, "chars": len(seg), "text": seg[:12000]}) + "\n")
    print(f"{n} segments, {k} candidates -> {out}")


if __name__ == "__main__":
    main()
