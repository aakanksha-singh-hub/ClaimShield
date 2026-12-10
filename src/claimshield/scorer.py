"""Scoring: per-deduction records, summary metrics, bootstrap CIs, paired McNemar test.

A deduction counts as fully correct when the verdict matches AND the recoverable
amount is within Rs 1 of gold. Missing / unparseable predictions count as wrong.
"""
from __future__ import annotations

import json
import random
import re
from collections import defaultdict

import numpy as np
from scipy.stats import binomtest

from .prompts import parse_output
from .schema import Case

VERDICTS = ["valid", "invalid", "partially_valid", "cannot_determine"]


CLAUSE_START = re.compile(r"(cl\.|Sec\.|Excl0|Annexure|Conditions:|Voluntary Co-payment)")


def clause_id(citation: str) -> str:
    """'Arogya Sanjeevani Policy (Bajaj General (formerly Bajaj Allianz) - group) cl. 4.1 Note 2' -> 'cl.4.1note2'.

    Takes the text from the first clause-id token, so product/insurer names (which may contain
    nested brackets) are ignored."""
    m = CLAUSE_START.search(citation or "")
    c = citation[m.start():] if m else (citation or "")
    return re.sub(r"\s+", "", c.lower())


def _num(x):
    try:
        return float(str(x).replace(",", "").replace("Rs", "").strip())
    except (TypeError, ValueError):
        return None


def score_case(case: Case, completion: str | None, heldout: set[str]) -> tuple[dict, list[dict]]:
    pred = parse_output(completion or "")
    valid_json = bool(pred) and isinstance(pred.get("deductions"), list)
    by_id = {}
    if valid_json:
        for d in pred["deductions"]:
            if isinstance(d, dict) and "line_id" in d:
                by_id.setdefault(str(d["line_id"]), d)
    rows = []
    for g in case.gold.deductions:
        p = by_id.get(g.line_id, {})
        pv = p.get("verdict") if p.get("verdict") in VERDICTS else "missing"
        pr = _num(p.get("recoverable_amount"))
        rupee_ok = pr is not None and abs(pr - g.recoverable_amount) <= 1
        cit_ok = bool(p.get("citation")) and clause_id(g.citation) in re.sub(r"\s+", "", str(p.get("citation")).lower())
        rows.append({
            "case_id": case.case_id, "line_id": g.line_id, "policy_id": case.policy_id,
            "heldout_policy": case.policy_id in heldout, "language": case.language,
            "error_type": g.error_type, "gold_verdict": g.verdict, "pred_verdict": pv,
            "gold_recoverable": g.recoverable_amount, "pred_recoverable": pr,
            "verdict_ok": pv == g.verdict, "rupee_ok": rupee_ok, "citation_ok": cit_ok,
            "rupee_scored": g.rupee_exact, "cite_scored": g.cite_scored,
            "correct": pv == g.verdict and (rupee_ok or not g.rupee_exact),
        })
    pt = _num(pred.get("total_recoverable")) if valid_json else None
    crow = {"case_id": case.case_id, "policy_id": case.policy_id, "heldout_policy": case.policy_id in heldout,
            "language": case.language, "json_valid": valid_json, "gold_total": case.gold.total_recoverable,
            "pred_total": pt, "total_abs_err": abs((pt if pt is not None else 0.0) - case.gold.total_recoverable),
            "total_ok": pt is not None and abs(pt - case.gold.total_recoverable) <= 1,
            "total_scored": case.gold.total_exact,
            "all_deductions_correct": all(r["correct"] for r in rows)}
    return crow, rows


def macro_f1(gold: list[str], pred: list[str]) -> float:
    f1s = []
    for v in VERDICTS:
        tp = sum(g == v and p == v for g, p in zip(gold, pred))
        fp = sum(g != v and p == v for g, p in zip(gold, pred))
        fn = sum(g == v and p != v for g, p in zip(gold, pred))
        if tp + fp + fn == 0:
            continue
        f1s.append(0.0 if tp == 0 else 2 * tp / (2 * tp + fp + fn))
    return float(np.mean(f1s)) if f1s else 0.0


def _mean(xs):
    return float(np.mean(xs)) if xs else float("nan")


def summarize(case_rows: list[dict], ded_rows: list[dict]) -> dict:
    if not ded_rows:
        return {}
    return {
        "cases": len(case_rows),
        "deductions": len(ded_rows),
        "json_valid_rate": np.mean([c["json_valid"] for c in case_rows]),
        "verdict_macro_f1": macro_f1([r["gold_verdict"] for r in ded_rows], [r["pred_verdict"] for r in ded_rows]),
        "verdict_accuracy": np.mean([r["verdict_ok"] for r in ded_rows]),
        "rupee_accuracy": _mean([r["rupee_ok"] for r in ded_rows if r.get("rupee_scored", True)]),
        "citation_accuracy": _mean([r["citation_ok"] for r in ded_rows if r.get("cite_scored", True)]),
        "deduction_fully_correct": np.mean([r["correct"] for r in ded_rows]),
        "total_recoverable_mae": _mean([c["total_abs_err"] for c in case_rows if c.get("total_scored", True)]),
        "total_recoverable_exact": _mean([c["total_ok"] for c in case_rows if c.get("total_scored", True)]),
        "case_fully_correct": np.mean([c["all_deductions_correct"] for c in case_rows]),
    }


def bootstrap(case_rows, ded_rows, n=1000, seed=0) -> dict:
    """95% CIs by resampling cases."""
    rng = random.Random(seed)
    by_case = defaultdict(list)
    for r in ded_rows:
        by_case[r["case_id"]].append(r)
    ids = [c["case_id"] for c in case_rows]
    cmap = {c["case_id"]: c for c in case_rows}
    keys = ["verdict_macro_f1", "rupee_accuracy", "citation_accuracy", "deduction_fully_correct",
            "total_recoverable_mae", "total_recoverable_exact", "json_valid_rate"]
    samples = {k: [] for k in keys}
    for _ in range(n):
        pick = [rng.choice(ids) for _ in ids]
        s = summarize([cmap[i] for i in pick], [r for i in pick for r in by_case[i]])
        if not s:  # resample drew only cases with no deductions
            continue
        for k in keys:
            samples[k].append(s[k])
    return {k: (float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5))) if v else (float("nan"),) * 2
            for k, v in samples.items()}


def mcnemar(rows_a: list[dict], rows_b: list[dict]) -> dict:
    """Exact McNemar on per-deduction full correctness; rows aligned by (case_id, line_id)."""
    a = {(r["case_id"], r["line_id"]): r["correct"] for r in rows_a}
    b = {(r["case_id"], r["line_id"]): r["correct"] for r in rows_b}
    keys = a.keys() & b.keys()
    b01 = sum(1 for k in keys if not a[k] and b[k])  # A wrong, B right
    b10 = sum(1 for k in keys if a[k] and not b[k])
    n = b01 + b10
    p = binomtest(b01, n, 0.5).pvalue if n else 1.0
    return {"pairs": len(keys), "a_wrong_b_right": b01, "a_right_b_wrong": b10, "p_value": p}


def paired_total_error(cases_a: list[dict], cases_b: list[dict], n=5000, seed=0) -> dict:
    """Paired comparison of |predicted - gold| total_recoverable per case (a = baseline, b = system).
    Wilcoxon signed-rank p (two-sided) and a paired bootstrap 95% CI of mean(err_a - err_b); > 0 favours b."""
    from scipy.stats import wilcoxon
    a = {c["case_id"]: c for c in cases_a if c.get("total_scored", True)}
    b = {c["case_id"]: c for c in cases_b if c.get("total_scored", True)}
    ids = sorted(set(a) & set(b))
    ea = np.array([a[i]["total_abs_err"] for i in ids], float)
    eb = np.array([b[i]["total_abs_err"] for i in ids], float)
    d = ea - eb
    rng = np.random.default_rng(seed)
    boot = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(n)] if len(d) else [float("nan")]
    return {"cases": len(ids), "mae_a": float(ea.mean()) if len(d) else None, "mae_b": float(eb.mean()) if len(d) else None,
            "b_better": int((d > 0).sum()), "b_worse": int((d < 0).sum()), "ties": int((d == 0).sum()),
            "wilcoxon_p": float(wilcoxon(ea, eb).pvalue) if (d != 0).any() else 1.0,
            "mae_diff_ci95": [float(x) for x in np.percentile(boot, [2.5, 97.5])]}


def breakdown(ded_rows, key) -> dict:
    groups = defaultdict(list)
    for r in ded_rows:
        groups[str(r[key])].append(r)
    return {k: {"n": len(v), "verdict_acc": float(np.mean([r["verdict_ok"] for r in v])),
                "rupee_acc": _mean([r["rupee_ok"] for r in v if r.get("rupee_scored", True)]),
                "fully_correct": float(np.mean([r["correct"] for r in v]))}
            for k, v in sorted(groups.items())}


def score_file(cases: list[Case], preds: dict[str, str], heldout: set[str]) -> dict:
    case_rows, ded_rows = [], []
    for c in cases:
        cr, dr = score_case(c, preds.get(c.case_id), heldout)
        case_rows.append(cr)
        ded_rows += dr
    out = {"summary": summarize(case_rows, ded_rows), "ci95": bootstrap(case_rows, ded_rows),
           "by_error_type": breakdown(ded_rows, "error_type"), "by_heldout_policy": breakdown(ded_rows, "heldout_policy"),
           "by_language": breakdown(ded_rows, "language"), "by_gold_verdict": breakdown(ded_rows, "gold_verdict")}
    return json.loads(json.dumps({"metrics": out, "_rows": ded_rows, "_cases": case_rows}, default=float))
