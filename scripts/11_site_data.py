"""Build site/data.js from real project outputs (awards, metrics, predictions).

Everything the website shows as a number comes from here. Re-run after any
evaluation finishes:  .venv/bin/python scripts/11_site_data.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from claimshield.prompts import parse_output  # same parser the scorer uses

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "site" / "data.js"
PEAK_CASE = "AW04"
SYSTEMS = [  # (key, label) in display order; missing systems are skipped
    ("base", "Qwen3.5-4B, zero-shot"),
    ("base3shot", "Qwen3.5-4B, 3-shot"),
    ("reference", "Qwen3.5-397B, zero-shot"),
    ("pilot", "ClaimShield pilot (21 steps)"),
    ("claimshield", "ClaimShield v1 (4B, fine-tuned)"),
    ("followup", "ClaimShield v2 (4B, + award-style data)"),
]
METRICS = ["verdict_macro_f1", "rupee_accuracy", "citation_accuracy",
           "deduction_fully_correct", "json_valid_rate", "total_recoverable_mae", "case_fully_correct"]


def short_insurer(pid: str) -> str:
    name = pid.split(":", 1)[-1]
    name = re.sub(r"\b(Co\.?|Company|Ltd\.?|Limited|General|Insurance|Health)\b", "", name)
    name = re.sub(r"^The\s+", "", name).strip(" .")
    return re.sub(r"\s+", " ", name) or "Insurer"


def prediction(system: str, case_id: str) -> dict | None:
    p = ROOT / "results" / f"predictions_{system}_awards.jsonl"
    if not p.exists():
        return None
    for line in p.open():
        r = json.loads(line)
        if r.get("case_id") == case_id:
            j = parse_output(r.get("completion") or "")
            if not j or not isinstance(j.get("deductions"), list):
                return {"valid_json": False}
            ds = j.get("deductions", [])
            return {
                "valid_json": True,
                "verdicts": {d.get("line_id"): d.get("verdict") for d in ds},
                "total": sum(float(d.get("recoverable_amount") or 0) for d in ds),
            }
    return None


def tryit_cases(n=6):
    """First n fresh-set awards (in file order, no picking) with 2-4 deductions: the released model's recorded
    answer and the Ombudsman's decision, for the interactive chapter."""
    import re
    rel = __import__("yaml").safe_load((ROOT / "configs/release.yaml").read_text())["release_system"]
    pf = ROOT / f"results/predictions_{rel}_awards3.jsonl"
    if not pf.exists():
        return []
    preds = {json.loads(l)["case_id"]: json.loads(l)["completion"] for l in pf.open()}
    out = []
    for line in (ROOT / "data/awards_third/awards.jsonl").open():
        c = json.loads(line)
        deds = c["settlement"]["deductions"]
        if not 2 <= len(deds) <= 4 or c["case_id"] not in preds:
            continue
        m = re.search(r"\{.*\}", preds[c["case_id"]].split("GRIEVANCE:")[0], re.S)
        try:
            pj = {d["line_id"]: d for d in json.loads(m.group(0))["deductions"]} if m else {}
        except (json.JSONDecodeError, KeyError, TypeError):
            pj = {}
        gold = {g["line_id"]: g for g in c["gold"]["deductions"]}
        rows = []
        for d in deds:
            p, g = pj.get(d["line_id"], {}), gold[d["line_id"]]
            rows.append({"id": d["line_id"], "amount": d["amount"], "reason": d["reason"],
                         "m_verdict": p.get("verdict", "no answer"), "m_rec": p.get("recoverable_amount"),
                         "m_expl": p.get("explanation", ""), "g_verdict": g["verdict"],
                         "g_rec": g["recoverable_amount"], "g_expl": g["explanation"]})
        out.append({"id": c["case_id"], "insurer": c["policy_id"].replace("award:", ""),
                    "diagnosis": c["bill"]["diagnosis"].split(";")[0], "claimed": c["settlement"]["claimed"],
                    "rows": rows})
        if len(out) == n:
            break
    return out


def main() -> None:
    cases = [json.loads(l) for l in (ROOT / "data/awards/awards.jsonl").open()]
    ledger = []
    for c in cases:
        g = c["gold"]
        ded = sum(d["amount"] for d in c["settlement"]["deductions"])
        ledger.append({
            "id": c["case_id"],
            "insurer": short_insurer(c["policy_id"]),
            "diagnosis": c["bill"]["diagnosis"].split(";")[0].split("(")[0].strip(),
            "deducted": ded,
            "set_aside": g["total_recoverable"],
            "lines": len(g["deductions"]),
            "lines_set_aside": sum(d["verdict"] != "valid" for d in g["deductions"]),
        })

    peak = next(c for c in cases if c["case_id"] == PEAK_CASE)
    gold = {d["line_id"]: d for d in peak["gold"]["deductions"]}
    bill = {b["line_id"]: b for b in peak["bill"]["lines"]}
    sheet = {
        "id": peak["case_id"],
        "insurer": peak["policy_id"].split(":", 1)[-1],
        "diagnosis": peak["bill"]["diagnosis"],
        "sum_insured": peak["schedule"]["sum_insured"],
        "days": peak["bill"]["admission_days"],
        "room_rate": peak["bill"]["room_rate_per_day"],
        "claimed": peak["settlement"]["claimed"],
        "paid": peak["settlement"]["paid"],
        "bill": peak["bill"]["lines"],
        "deductions": [{
            "line_id": d["line_id"],
            "bill_line": bill[d["bill_line_id"]]["description"],
            "bill_amount": bill[d["bill_line_id"]]["amount"],
            "amount": d["amount"],
            "reason": d["reason"],
            "verdict": gold[d["line_id"]]["verdict"],
            "recoverable": gold[d["line_id"]]["recoverable_amount"],
            "citation": gold[d["line_id"]]["citation"].split(") ", 1)[-1]
            if "cl." in gold[d["line_id"]]["citation"] else "",
            "explanation": gold[d["line_id"]]["explanation"],
        } for d in peak["settlement"]["deductions"]],
        "total_recoverable": peak["gold"]["total_recoverable"],
        # 1% of sum insured per day: the limit the insurer itself quotes in deduction D1
        "room_cap": peak["schedule"]["sum_insured"] * 0.01,
        "deducted": sum(d["amount"] for d in peak["settlement"]["deductions"]),
        "predictions": {k: prediction(k, PEAK_CASE) for k, _ in SYSTEMS},
    }

    mpath = ROOT / "results/metrics.json"
    m = json.loads(mpath.read_text()) if mpath.exists() else {"metrics": {}}
    results = {}
    for split in ("awards3", "awards2", "awards", "test", "test_hi"):
        rows = []
        for key, label in SYSTEMS:
            s = m["metrics"].get(f"{key}/{split}")
            if not s:
                continue
            rows.append({
                "system": key, "label": label,
                "cases": s["summary"]["cases"], "deductions": s["summary"]["deductions"],
                **{k: s["summary"][k] for k in METRICS},
                "ci_f1": s["ci95"]["verdict_macro_f1"],
            })
        if rows:
            results[split] = rows

    syn = json.loads((ROOT / "data/synthetic/stats.json").read_text())
    data = {
        "awards": {
            "cases": len(cases),
            "deductions": sum(l["lines"] for l in ledger),
            "set_aside_lines": sum(l["lines_set_aside"] for l in ledger),
            "set_aside_rupees": sum(l["set_aside"] for l in ledger),
            "deducted_rupees": sum(l["deducted"] for l in ledger),
            "ledger": ledger,
        },
        "sheet": sheet,
        "results": results,
        "mcnemar": m.get("mcnemar_vs_base", {}),
        "mcnemar_v2_vs_v1": m.get("mcnemar_v2_vs_v1", {}),
        "released": __import__("yaml").safe_load((ROOT / "configs/release.yaml").read_text())["release_system"],
        "synthetic": syn,
        "policies": len(list((ROOT / "policies").glob("*.yaml"))),
        "train": json.loads((ROOT / "data/adaption/final_train_stats.json").read_text()),
        "invent_kept": json.loads((ROOT / "data/adaption/invented_reasons_curation.json").read_text())["curated_kept"],
        "followup": json.loads((ROOT / "data/adaption/final_followup_stats.json").read_text()),
        "gate": json.loads((ROOT / "data/adaption/gate_adapt_train.json").read_text())["reasons"],
        "test_cases": sum(1 for _ in (ROOT / "data/synthetic/test.jsonl").open()),
        "reasonable_customary": sum(
            d["error_type"] == "award:reasonable_customary"
            for c in cases for d in c["gold"]["deductions"]),
    }
    data["tryit"] = tryit_cases()
    links = ROOT / "release" / "links.json"  # filled in at release time
    data["links"] = json.loads(links.read_text()) if links.exists() else {}
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("window.CS_DATA = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n")
    print("wrote", OUT, "systems:", {k: [r["system"] for r in v] for k, v in results.items()})


if __name__ == "__main__":
    main()
