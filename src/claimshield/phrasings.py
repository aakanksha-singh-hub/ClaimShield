"""Invented insurer reason phrasings (Adaptive Data "Invent a Dataset") -> wording variety, labels untouched.

The invented rows are short reason texts per deduction category. They are filtered (no digits, no names, length),
split by hash into disjoint train / test pools (so test phrasings are unseen in training), and substituted into the
deduction sheet of a prompt. Only the free-text reason changes: amounts, line ids and the gold audit do not.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
from pathlib import Path

from .schema import Case

CATEGORY_TO_CODES = {
    "room rent": ["room_excess", "icu_excess"],
    "proportionate": ["proportionate"],
    "non-payable": ["non_payable"], "non payable": ["non_payable"],
    "co-pay": ["copay"], "copay": ["copay"], "co-payment": ["copay"],
    "sub-limit": ["sublimit"], "sublimit": ["sublimit"], "capping": ["sublimit"],
    "waiting": ["waiting_period"],
}
BAD = re.compile(r"\d|\b(Mr|Mrs|Ms|Dr|Shri|Smt)\b\.?|@|policy no", re.I)


def _codes(category_text: str) -> list[str]:
    t = category_text.lower()
    for k, v in CATEGORY_TO_CODES.items():
        if k in t:
            return v
    return []


def build_pool(rows: list[dict]) -> tuple[dict, dict]:
    """rows: invented dataset rows with 'prompt' (category) and 'completion' (reason). -> pool, stats."""
    pool: dict[str, dict[str, list[str]]] = {}
    stats = {"rows": len(rows), "kept": 0, "dropped_digits_or_names": 0, "dropped_length": 0, "unmapped": 0}
    seen = set()
    for r in rows:
        cat = str(r.get("prompt") or r.get("enhanced_prompt") or "")
        txt = str(r.get("completion") or r.get("enhanced_completion") or "").strip().strip('"').strip()
        txt = re.sub(r"\s+", " ", txt)
        codes = _codes(cat)
        if not codes:
            stats["unmapped"] += 1
            continue
        if BAD.search(txt):
            stats["dropped_digits_or_names"] += 1
            continue
        if not 8 <= len(txt) <= 110:
            stats["dropped_length"] += 1
            continue
        if txt.lower() in seen:
            continue
        seen.add(txt.lower())
        split = "test" if int(hashlib.md5(txt.lower().encode()).hexdigest(), 16) % 2 else "train"
        for code in codes:
            pool.setdefault(code, {"train": [], "test": []})[split].append(txt)
        stats["kept"] += 1
    return pool, stats


def load_pool(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def substitute(case: Case, pool: dict, split: str, share: float) -> tuple[Case, int]:
    """Return a copy of the case with some deduction reasons replaced by invented phrasings of the same category.
    Deterministic per case id. Amounts, line ids and the gold audit are untouched."""
    rng = random.Random(int(hashlib.md5(f"invent:{case.case_id}".encode()).hexdigest(), 16))
    deds, n = [], 0
    for d in case.settlement.deductions:
        choices = pool.get(d.reason_code, {}).get(split, [])
        if choices and rng.random() < share:
            d = d.model_copy(update={"reason": rng.choice(choices)})
            n += 1
        deds.append(d)
    st = case.settlement.model_copy(update={"deductions": deds})
    return case.model_copy(update={"settlement": st}), n


def chosen(case_id: str, frac: float) -> bool:
    return int(hashlib.md5(f"pick:{case_id}".encode()).hexdigest(), 16) % 1000 < frac * 1000
