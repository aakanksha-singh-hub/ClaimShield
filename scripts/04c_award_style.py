"""Step 4c: award-style synthetic training cases for the follow-up run.

Why: on the 35 Ombudsman awards the main-run model misses deductions the insurer should not have made (42 gold
invalid, only 11 caught; release/confusion.md). The awards look different from our synthetic cases: lumped bill
heads ("OT and other charges"), terse insurer reasons, mostly Mediclaim wordings, only the clauses in dispute,
and a much higher share of wrong deductions (44% vs about 15%).

What this does (labels still come only from the rule engine; no new rules):
  1. generate cases with the same generator but award-like weights (more injected errors, more room-excess and
     within-cap cases, Mediclaim weighted up, few clean cases);
  2. lump bill lines that carry no deduction into coarse heads, then RE-AUDIT the lumped case with the engine and
     keep the lumped version only if every verdict and rupee amount is unchanged;
  3. replace insurer reasons with terse phrasings (generic ones written here plus the Invent train-split
     phrasings); the engine judges reason codes, never reason text;
  4. render only the policy clauses that matter for the sheet (as awards quote them).

Leakage guard: nothing here reads data/awards or raw/awards. The 35-award test set influenced only the choice of
weights and style (disclosed in the results), not any case content.

  python scripts/04c_award_style.py        -> data/synthetic/train_award{,_sft}.jsonl, val_award{,_sft}.jsonl
"""
from __future__ import annotations

import collections
import json
import random
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from claimshield.generator import GenCfg, InjectorMismatch, make_case  # noqa: E402
from claimshield.prompts import SYSTEM, grievance, policy_terms, render_input, render_output  # noqa: E402
from claimshield.rules import AmbiguousCase, audit, load_policy  # noqa: E402
from claimshield.schema import Bill, BillLine, Category  # noqa: E402

OUT = ROOT / "data" / "synthetic"
SIZES = {"train": 1500, "val": 150}
ID_OFFSET = 10000          # train-10000.. so ids never collide with the main set and match 06's id regex

ERRORS = {"prop_on_pharmacy": 0.8, "prop_on_diagnostics": 0.8, "prop_on_implants": 0.8, "prop_on_consumables": 0.7,
          "prop_on_icu": 0.8, "prop_without_differential_billing": 0.85, "rider_ignored": 0.85,
          "copay_on_billed_not_admissible": 0.5, "copay_not_applicable": 0.6, "wrong_sublimit": 0.6,
          "waiting_period_misapplied": 0.6, "non_payable_misclassified": 0.85, "arithmetic_error": 0.35,
          "double_deduction": 0.2}
ARCHETYPES = {"room_excess": 0.45, "within_cap": 0.25, "icu_stay": 0.08, "cataract": 0.05, "waiting": 0.09,
              "accident": 0.08}
POLICY_WEIGHTS = {"nia_mediclaim": 4.0}

# Terse insurer reasons. Written generically (not copied from any test award); the engine ignores reason text.
TERSE = {
    "room_excess": ["Room rent restricted", "Excess room rent disallowed", "Room charges over eligibility",
                    "Restricted to eligible room rent", "Room rent capped as per policy"],
    "icu_excess": ["ICU charges restricted", "ICU rent over limit", "ICU capped as per policy"],
    "proportionate": ["Prop. ded.", "Proportionate deduction", "Restricted in ratio of room rent",
                      "Associated charges restricted", "Deducted proportionately", "Ratio deduction on room category"],
    "non_payable": ["Not payable", "NME", "Non-payable items", "Not admissible as per policy", "Excluded item",
                    "Not covered"],
    "copay": ["Co-pay", "Co-payment deducted", "Co-pay as per terms"],
    "sublimit": ["Restricted to limit", "Capped as per policy", "Sub-limit applied"],
    "waiting_period": ["Not admissible: waiting period", "PED exclusion", "Excluded under waiting period"],
}
LUMP = {  # coarse head -> member categories (only lines with no deduction are lumped)
    "Professional fees (doctor, surgeon, anaesthetist)": {Category.doctor, Category.surgeon, Category.anaesthesia},
    "OT and procedure charges": {Category.ot, Category.procedure},
    "Medicines, consumables and investigations": {Category.pharmacy, Category.consumables, Category.diagnostics,
                                                  Category.ppe},
    "Sundry hospital items": {Category.non_medical, Category.implants},
}


def invent_reasons() -> dict[str, list[str]]:
    p = ROOT / "data" / "adaption" / "invented_reasons.json"
    if not p.exists():
        return {}
    return {k: v.get("train", []) for k, v in json.loads(p.read_text()).items()}  # train split only


def verdicts(a):
    return [(d.line_id, d.verdict, round(d.recoverable_amount)) for d in a.deductions], round(a.total_recoverable)


def lump(rng, case, policy):
    """Lump undeducted lines into coarse heads; keep only if the engine's audit is unchanged."""
    deducted = {d.bill_line_id for d in case.settlement.deductions}
    groups = collections.defaultdict(list)
    for l in case.bill.lines:
        if l.line_id in deducted or l.category in (Category.room, Category.icu):
            continue
        for head, cats in LUMP.items():
            if l.category in cats:
                groups[head].append(l)
    groups = {h: ls for h, ls in groups.items() if len(ls) >= 2 and rng.random() < 0.8}
    if not groups:
        return case, False
    merged_ids = {l.line_id for ls in groups.values() for l in ls}
    new, remap = [], {}
    for l in case.bill.lines:
        if l.line_id in merged_ids:
            head = next(h for h, ls in groups.items() if l in ls)
            if not any(n.description == head for n in new):
                new.append(BillLine(line_id="", category=Category.other, description=head,
                                    amount=sum(x.amount for x in groups[head])))
            continue
        new.append(l.model_copy())
    for i, l in enumerate(new):
        if l.line_id:
            remap[l.line_id] = f"B{i + 1}"
        l.line_id = f"B{i + 1}"
    bill = case.bill.model_copy(update={"lines": new})
    st = case.settlement.model_copy(deep=True)
    for d in st.deductions:
        if d.bill_line_id:
            d.bill_line_id = remap[d.bill_line_id]
    try:
        gold = audit(policy, case.schedule, bill, st, case.hospital_differential_billing)
    except (AmbiguousCase, KeyError, ValueError):
        return case, False
    if verdicts(gold) != verdicts(case.gold):
        return case, False
    for v, old in zip(gold.deductions, case.gold.deductions):
        v.error_type = old.error_type
    return case.model_copy(update={"bill": bill, "settlement": st, "gold": gold}), True


def trim_terms(text: str, case) -> str:
    """Keep only the clauses an award would quote for this sheet."""
    codes = {d.reason_code for d in case.settlement.deductions}
    has_icu = any(l.category == Category.icu for l in case.bill.lines)
    cited = " ".join(d.citation for d in case.gold.deductions)
    out = []
    for ln in text.split("\n"):
        low = ln.lower()
        cid = ln[1:ln.index("]")] if ln.startswith("[") and "]" in ln else None
        if cid and cid in cited:       # never drop a clause the gold answer cites
            out.append(ln)
            continue
        if "waiting period" in low and "waiting_period" not in codes:
            continue
        if "of sum insured or rs" in low and "sublimit" not in codes:   # rendered sub-limit lines only
            continue
        if ("not covered (list i)" in low or "subsumed" in low) and "non_payable" not in codes:
            continue
        if low.split("] ", 1)[-1].startswith("icu/iccu") and not has_icu:
            continue
        if ("co-payment" in low) and "copay" not in codes:
            continue
        out.append(ln)
    return "\n".join(out)


def main():
    cfg = yaml.safe_load((ROOT / "configs/generator.yaml").read_text())
    gc = GenCfg(errors=ERRORS, archetypes=ARCHETYPES, si_options=cfg["sum_insured_options"],
                db_weights=cfg["differential_billing"], db_weights_stated=cfg.get("differential_billing_stated_clause"),
                clean_case_prob=0.03)
    train_pols = cfg["train_policies"]                         # held-out policies stay unseen
    tw = [POLICY_WEIGHTS.get(x, 1.0) for x in train_pols]
    pols = {pid: load_policy(pid) for pid in train_pols}
    inv = invent_reasons()
    stats = {}
    for split, n in SIZES.items():
        rng = random.Random(f"{cfg['seed']}-award-{split}")
        cases, tries, skipped, lumped = [], 0, collections.Counter(), 0
        while len(cases) < n:
            tries += 1
            pid = rng.choices(train_pols, weights=tw)[0]
            cid = f"{split}-{ID_OFFSET + len(cases):05d}"
            try:
                c = make_case(rng, pols[pid], gc, cid, split)
            except InjectorMismatch:
                skipped["injector_mismatch"] += 1
                continue
            if c is None:
                skipped["none"] += 1
                continue
            c, did = lump(rng, c, pols[pid])
            lumped += did
            for d in c.settlement.deductions:
                pool = TERSE.get(d.reason_code, []) + inv.get(d.reason_code, [])
                if pool and rng.random() < 0.85:
                    d.reason = rng.choice(pool)
            c.seed = tries
            c.grievance = grievance(c, pols[pid])
            cases.append(c)
        with (OUT / f"{split}_award.jsonl").open("w") as f:
            for c in cases:
                f.write(c.model_dump_json() + "\n")
        with (OUT / f"{split}_award_sft.jsonl").open("w") as f:
            for c in cases:
                p = pols[c.policy_id]
                trimmed = trim_terms(policy_terms(p, c), c)
                for d in c.gold.deductions:   # every cited clause must be visible in the prompt
                    ids = [ln[1:ln.index("]")] for ln in trimmed.split("\n") if ln.startswith("[")]
                    assert not d.citation or any(i in d.citation for i in ids), (c.case_id, d.citation)
                prompt = render_input(c, p).replace(policy_terms(p, c), trimmed, 1)
                f.write(json.dumps({"id": c.case_id, "policy_id": c.policy_id, "language": c.language,
                                    "error_types": ",".join(c.error_types) or "none", "system": SYSTEM,
                                    "prompt": prompt, "completion": render_output(c)}, ensure_ascii=False) + "\n")
        rows = [d for c in cases for d in c.gold.deductions]
        verd = collections.Counter(d.verdict for d in rows)
        stats[split] = {"cases": len(cases), "attempts": tries, "skipped": dict(skipped), "lumped_cases": lumped,
                        "deductions": len(rows), "verdicts": dict(verd),
                        "valid_share": round(verd["valid"] / len(rows), 3),
                        "mean_bill_lines": round(sum(len(c.bill.lines) for c in cases) / len(cases), 1),
                        "error_types": dict(collections.Counter(d.error_type for d in rows)),
                        "policies": dict(collections.Counter(c.policy_id for c in cases))}
        print(split, json.dumps(stats[split]))
    (OUT / "award_style_stats.json").write_text(json.dumps(stats, indent=1))


if __name__ == "__main__":
    main()
