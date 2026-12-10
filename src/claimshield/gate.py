"""Label-preservation gate for rows returned by Adaptive Data (adapt / translate / expand).

Adaptive Data may rewrite prompts and completions with an LLM. ClaimShield's labels are
exact, so a returned row is accepted only if:
  completion: same deductions (line_id, verdict, basis, amount_deducted, recoverable_amount,
              clause id of citation), same copay_on_recovered and total_recoverable,
              a GRIEVANCE section present;
  prompt:     every number (>= 3 digits), bill/deduction line id and bracketed clause id
              of the original prompt is still present.
Otherwise the original text is kept for that part. Rates are reported.
"""
from __future__ import annotations

import re

from .prompts import parse_output
from .scorer import clause_id

NUM = re.compile(r"\d[\d,]{2,}")
IDS = re.compile(r"\b[BD]\d{1,2}\b")
CLS = re.compile(r"(?m)^\[([^\]]+)\]")  # clause ids that start a POLICY TERMS line


def _nums(s: str) -> set[str]:
    return {n.replace(",", "") for n in NUM.findall(s)}


def canon(j: dict | None):
    if not j or not isinstance(j.get("deductions"), list):
        return None
    try:
        ded = tuple((str(d["line_id"]), d["verdict"], d.get("basis"), round(float(d["amount_deducted"])),
                     round(float(d["recoverable_amount"])), clause_id(str(d.get("citation", ""))))
                    for d in j["deductions"])
        return ded, round(float(j.get("copay_on_recovered", 0))), round(float(j["total_recoverable"]))
    except (KeyError, TypeError, ValueError):
        return None


def completion_ok(orig: str, new: str) -> tuple[bool, str]:
    a, b = canon(parse_output(orig)), canon(parse_output(new))
    if b is None:
        return False, "unparseable"
    if a != b:
        return False, "labels_changed"
    if "GRIEVANCE:" not in new:
        return False, "no_grievance"
    return True, "ok"


def prompt_ok(orig: str, new: str) -> tuple[bool, str]:
    if not _nums(orig) <= _nums(new):
        return False, "numbers_changed"
    if not set(IDS.findall(orig)) <= set(IDS.findall(new)):
        return False, "line_ids_changed"
    if not set(CLS.findall(orig)) <= set(CLS.findall(new)):
        return False, "clause_ids_changed"
    return True, "ok"


NUMS_ANY = re.compile(r"\d[\d,]*(?:\.\d+)?")


def _numset(s: str) -> set[str]:
    return {n.replace(",", "").rstrip(".") for n in NUMS_ANY.findall(s)}


def repair(orig_prompt: str, orig_completion: str, new_completion: str) -> tuple[str, dict]:
    """Keep every label field from the rule engine; take rewritten explanation / grievance text
    only if all numbers in it already occur in the original prompt or gold completion."""
    import json as _json
    from .prompts import parse_output
    gold = parse_output(orig_completion)
    new = parse_output(new_completion) or {}
    allowed = _numset(orig_prompt) | _numset(orig_completion) | {str(i) for i in range(0, 13)}
    nd = {str(d.get("line_id")): d for d in new.get("deductions", []) if isinstance(d, dict)}
    st = {"expl_new": 0, "expl_kept_gold": 0, "grievance_new": 0}
    def same(x, d):
        try:
            return x.get("verdict") == d["verdict"] and round(float(x.get("recoverable_amount"))) == round(d["recoverable_amount"])
        except (TypeError, ValueError):
            return False
    for d in gold["deductions"]:
        x = nd.get(d["line_id"], {})
        e = x.get("explanation")
        if isinstance(e, str) and e.strip() and same(x, d) and _numset(e) <= allowed:
            d["explanation"] = e.strip()
            st["expl_new"] += 1
        else:
            st["expl_kept_gold"] += 1
    g_old = orig_completion.split("GRIEVANCE:", 1)[1].strip()
    g_new = new_completion.split("GRIEVANCE:", 1)[1].strip() if "GRIEVANCE:" in new_completion else ""
    g_new = g_new.strip("` \n")
    try:
        total_same = round(float(new.get("total_recoverable"))) == round(gold["total_recoverable"])
    except (TypeError, ValueError):
        total_same = False
    if g_new and total_same and _numset(g_new) <= allowed and len(g_new.split()) <= 150:
        grievance, st["grievance_new"] = g_new, 1
    else:
        grievance = g_old
    return _json.dumps(gold, ensure_ascii=False) + "\n\nGRIEVANCE:\n" + grievance, st
