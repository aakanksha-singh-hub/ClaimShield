"""Synthetic claim cases: realistic bills + insurer deduction sheets with injected errors.

Gold labels always come from the rule engine (rules.audit), never from the injector.
The injector's own expectation (error rows must come out non-valid, untouched rows
valid) is checked against the engine as an independent consistency test.

Amount ranges are illustrative (order-of-magnitude for Indian private hospitals) and
are NOT calibrated to a public rate list; labels do not depend on them.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

from .nonpayable import LIST_I, LIST_II, LIST_III, LIST_IV, PAYABLE_NOT_LISTED
from .rules import AmbiguousCase, audit, compute, load_policy, rupee
from .schema import Bill, BillLine, Case, Category, Deduction, Policy, Schedule, Settlement

# --------------------------------------------------------------------------- #
# clinical scenarios: (condition_key, diagnosis, procedure, kind, days range, accident)
MEDICAL = [
    ("dengue", "Dengue fever with thrombocytopenia", None),
    ("pneumonia", "Community-acquired pneumonia", None),
    ("typhoid", "Enteric (typhoid) fever", None),
    ("gastroenteritis", "Acute gastroenteritis with dehydration", None),
    ("malaria", "Plasmodium vivax malaria", None),
    ("uti", "Acute pyelonephritis", None),
    ("diabetes", "Uncontrolled type 2 diabetes with ketoacidosis", None),
    ("hypertension", "Hypertensive urgency", None),
]
SURGICAL = [
    ("appendicitis", "Acute appendicitis", "Laparoscopic appendectomy"),
    ("hernia", "Inguinal hernia", "Laparoscopic hernioplasty with mesh"),
    ("calculi", "Gall bladder stones (cholelithiasis)", "Laparoscopic cholecystectomy"),
    ("calculi", "Right ureteric calculus", "URSL with DJ stenting"),
    ("piles_fistula", "Fistula in ano", "Fistulectomy"),
    ("benign_ent", "Chronic tonsillitis", "Tonsillectomy"),
]
IMPLANT = [
    ("fracture", "Fracture shaft of femur (road traffic accident)", "Open reduction internal fixation (plating)", True),
    ("joint_replacement", "Osteoarthritis right knee", "Total knee replacement", False),
    ("cardiac", "Acute coronary syndrome", "Coronary angioplasty with one drug-eluting stent", False),
]
MEDICAL_ACCIDENT = [("head_injury", "Head injury (fall), observation", None)]

REASONS = {
    "room_excess": ["Room rent restricted to eligibility of Rs {cap}/day", "Excess room rent over policy limit",
                    "Room charges beyond entitlement disallowed"],
    "icu_excess": ["ICU charges restricted to policy limit", "Excess ICU charges"],
    "proportionate": ["Proportionate deduction as room category higher than eligible",
                      "Deducted proportionately due to room rent excess", "Proportionate deduction @ {pct}%"],
    "non_payable": ["Non-payable item as per IRDAI list", "Not payable - non-medical expense",
                    "Disallowed: not payable as per policy annexure"],
    "copay": ["Co-payment {cp}% as per policy", "Co-pay deducted as per terms"],
    "sublimit": ["Restricted to sub-limit for {cond}", "Capping as per policy sub-limit"],
    "waiting_period": ["Claim not admissible: treatment falls under waiting period exclusion",
                       "Repudiated under waiting period clause"],
}


@dataclass
class GenCfg:
    errors: dict
    archetypes: dict
    si_options: list
    db_weights: dict
    db_weights_stated: dict | None = None
    clean_case_prob: float = 0.12


def _w(rng, d: dict):
    ks = list(d)
    return rng.choices(ks, weights=[d[k] for k in ks])[0]


def _r(rng, lo, hi, step=100):
    return float(round(rng.uniform(lo, hi) / step) * step)


# --------------------------------------------------------------------------- #
class Builder:
    def __init__(self, rng: random.Random, policy: Policy, cfg: GenCfg):
        self.rng, self.p, self.cfg = rng, policy, cfg
        self.lines: list[BillLine] = []

    def add(self, cat, desc, amt, days=None):
        self.lines.append(BillLine(line_id=f"B{len(self.lines)+1}", category=cat, description=desc,
                                   amount=float(rupee(amt)), days=days))

    def room_cap(self, si):
        p = self.p
        c = p.room_cap_value * si if p.room_cap_type == "pct_si" else p.room_cap_value
        return min(c, p.room_cap_max) if p.room_cap_max else c

    def icu_cap(self, si):
        p = self.p
        c = p.icu_cap_value * si if p.icu_cap_type == "pct_si" else p.icu_cap_value
        return min(c, p.icu_cap_max) if p.icu_cap_max else c


def make_case(rng: random.Random, policy: Policy, cfg: GenCfg, case_id: str, split: str) -> Case | None:
    arch = _w(rng, cfg.archetypes)
    p = policy
    is_as = p.prop_on_icu_per_wording
    si = rng.choice(cfg.si_options if not is_as else [o for o in cfg.si_options if o <= 500000])
    b = Builder(rng, p, cfg)
    sched = Schedule(sum_insured=si, policy_age_days=rng.randint(400, 2500))
    if p.copay and p.copay.trigger == "zone_mismatch":
        sched.zone_opted = rng.choice(["zone1", "zone2", "zone2"])
        sched.treated_zone = rng.choice(["zone1", "zone2"])
    if p.copay and p.copay.trigger == "opted" and si >= 200000:
        sched.copay_opted_pct = rng.choice([0.0, 0.0, 0.1, 0.2])
    if "no_proportionate_deduction" in p.riders and si >= 200000 and rng.random() < 0.25:
        sched.riders = ["no_proportionate_deduction"]
    db = _w(rng, cfg.db_weights_stated if (p.prop_needs_differential_billing == "stated" and cfg.db_weights_stated)
            else cfg.db_weights)

    accident, eyes, is_ped = False, 0, False
    room_cap = b.room_cap(si)
    if arch == "cataract":
        if not p.sublimits:
            arch = "within_cap"
        else:
            key, diag, proc = "cataract", "Senile cataract, right eye", "Phacoemulsification with foldable IOL"
            eyes, days = 1, 1
    if arch in ("room_excess", "within_cap", "icu_stay", "waiting"):
        kind = rng.choice(["medical", "surgical", "surgical", "implant"] if arch != "icu_stay" else ["implant"])
        if kind == "medical":
            key, diag, proc = rng.choice(MEDICAL)
        elif kind == "surgical":
            key, diag, proc = rng.choice(SURGICAL)
        else:
            key, diag, proc, accident = rng.choice(IMPLANT)
        days = rng.randint(2, 7)
    if arch == "accident":
        key, diag, proc, accident = rng.choice(IMPLANT[:1]) if rng.random() < 0.7 else (*MEDICAL_ACCIDENT[0], True)
        days = rng.randint(2, 6)
        if rng.random() < 0.4:
            sched.policy_age_days = rng.randint(3, 29)  # inside the initial 30 days
    if arch == "icu_stay" and key != "cardiac" and rng.random() < 0.5:
        key, diag, proc, accident = IMPLANT[2]

    # ---------- room ----------
    excess = arch in ("room_excess",) or (arch in ("accident", "waiting") and rng.random() < 0.4)
    if arch == "icu_stay" and is_as:
        excess = False
    if arch == "icu_stay" and not is_as:
        excess = rng.random() < 0.7
    if arch == "cataract":
        excess = False
    if excess:
        rate = max(room_cap + 500, _r(rng, room_cap * 1.2, room_cap * 2.6, 500))
    else:
        rate = min(room_cap, _r(rng, room_cap * 0.5, room_cap, 250)) if room_cap < 1e9 else 3000
    rate = float(max(500, rate))
    ward_days = days
    icu_days = 0
    if arch == "icu_stay":
        icu_days = rng.randint(1, 3)
        ward_days = max(1, days - icu_days)
    if arch != "cataract":
        b.add(Category.room, "Room rent incl. nursing - " + ("deluxe single" if excess else "twin sharing"),
              rate * ward_days, ward_days)
    icu_rate = 0.0
    if icu_days:
        icap = b.icu_cap(si)
        icu_rate = _r(rng, icap * 0.6, icap * (1.35 if rng.random() < 0.35 else 0.98), 250)
        b.add(Category.icu, "ICU / ICCU charges", icu_rate * icu_days, icu_days)

    # ---------- clinical lines ----------
    scale = min(1.0, si / 300000) ** 0.5
    if arch == "cataract":
        b.add(Category.procedure, "Cataract surgery package (phaco + IOL)", _r(rng, 35000, 90000, 500))
        b.add(Category.pharmacy, "Medicines and eye drops", _r(rng, 1500, 6000))
        b.add(Category.diagnostics, "Pre-operative investigations (A-scan, biometry, blood)", _r(rng, 1500, 5000))
    else:
        b.add(Category.doctor, f"Consultant visits ({days} days)", _r(rng, 800, 1600) * days)
        if proc:
            surg = _r(rng, 15000, 60000) * scale + 5000
            b.add(Category.surgeon, f"Surgeon fee - {proc}", surg)
            b.add(Category.anaesthesia, "Anaesthetist fee", surg * rng.uniform(0.2, 0.35))
            b.add(Category.ot, "Operation theatre charges", _r(rng, 8000, 30000) * scale + 3000)
        if key == "cardiac":
            b.add(Category.procedure, "Cath lab procedure charges", _r(rng, 15000, 35000))
        b.add(Category.pharmacy, "Pharmacy - drugs and IV fluids", _r(rng, 3000, 25000) * scale + 1000)
        b.add(Category.consumables, rng.choice(PAYABLE_NOT_LISTED[:4] + PAYABLE_NOT_LISTED[5:]), _r(rng, 500, 4000))
        b.add(Category.consumables, "Surgical and medical consumables", _r(rng, 2000, 12000) * scale + 500)
        b.add(Category.diagnostics, "Laboratory and radiology", _r(rng, 3000, 20000) * scale + 1000)
        if key in ("fracture", "joint_replacement", "cardiac"):
            desc, lo, hi = {"fracture": ("Implant - locking plate and screws", 20000, 60000),
                            "joint_replacement": ("Implant - knee prosthesis", 80000, 150000),
                            "cardiac": ("Implant - drug-eluting stent", 28000, 38000)}[key]
            b.add(Category.implants, desc, _r(rng, lo, hi, 500))
        if rng.random() < 0.45:
            b.add(Category.ppe, "PPE KIT", _r(rng, 800, 4500))
    # non-payable / subsumed items
    for lst in rng.sample([LIST_I, LIST_II, LIST_III, LIST_IV], k=rng.randint(1, 2)):
        b.add(Category.non_medical, rng.choice(lst), _r(rng, 150, 2500, 50))

    total = sum(l.amount for l in b.lines)
    if total > 0.85 * si:
        return None  # keep claims inside the sum insured (SI exhaustion is out of scope)

    # waiting / PED
    if arch == "waiting":
        ws = [w for w in p.waiting_periods if (key in w.applies_to) or ("ped" in w.applies_to) or not w.applies_to]
        w = rng.choice(ws)
        if "ped" in w.applies_to:
            is_ped = True
            sched.declared_ped = [diag]
        if w.applies_to == [] and rng.random() < 0.5:
            pass
        sched.policy_age_days = (rng.randint(max(1, w.days - 400), w.days - 1) if rng.random() < 0.5
                                 else rng.randint(w.days, w.days + 500))

    # keep policy age clear of month-vs-day ambiguity around month-based waiting periods
    for w in p.waiting_periods:
        if w.months and (key in w.applies_to or ("ped" in w.applies_to and is_ped)):
            lo, hi = w.months * 30 - 15, round(w.months * 30.44) + 15
            if lo <= sched.policy_age_days <= hi:
                sched.policy_age_days = lo - rng.randint(1, 60) if sched.policy_age_days < w.days else hi + rng.randint(1, 60)
    bill = Bill(admission_days=days, diagnosis=diag, condition_key=key, procedure=proc, is_accident=accident,
                is_ped=is_ped, room_rate_per_day=rate, icu_rate_per_day=icu_rate, eyes_operated=eyes,
                room_type="deluxe single" if excess else "twin sharing", lines=b.lines,
                hospital=rng.choice(["City Multispeciality Hospital", "Sunrise Hospital", "Lifeline Medical Centre",
                                     "Shree Hospital & Research Centre", "Metro Care Hospital"]))
    try:
        comp = compute(p, sched, bill, db)
    except AmbiguousCase:
        return None
    rows, tags = correct_sheet(rng, comp, bill, sched, arch)
    rows, tags = inject(rng, cfg, comp, bill, sched, db, arch, rows, tags)
    rows, tags = add_copay(rng, comp, bill, sched, rows, tags, cfg)
    ded = [Deduction(line_id=f"D{i+1}", bill_line_id=bl, amount=a, reason=reason_text(rng, rc, comp, bill),
                     reason_code=rc) for i, (bl, a, rc) in enumerate(rows)]
    claimed = float(sum(l.amount for l in bill.lines))
    st = Settlement(claimed=claimed, deductions=ded, paid=float(claimed - sum(d.amount for d in ded)))
    gold = audit(p, sched, bill, st, db)
    for v, t in zip(gold.deductions, tags):
        v.error_type = t
    _consistency(gold, tags, case_id)
    return Case(case_id=case_id, split=split, policy_id=p.policy_id, hospital_differential_billing=db,
                schedule=sched, bill=bill, settlement=st, gold=gold,
                error_types=sorted({t for t in tags if t != "correct_deduction"}))


def correct_sheet(rng, comp, bill, sched, arch):
    if comp.waiting[0]:
        return [(None, comp.total_billed, "waiting_period")], ["correct_deduction"]
    rows, tags = [], []
    for l in bill.lines:
        r = comp.lines[l.line_id]
        if r.amount > 0:
            rc = {"subsumed": "non_payable"}.get(r.reason, r.reason)
            rows.append((l.line_id, r.amount, rc))
            tags.append("db_unknown" if r.cannot_determine else "correct_deduction")
    if comp.sublimit_ded > 0:
        rows.append((None, comp.sublimit_ded, "sublimit"))
        tags.append("correct_deduction")
    return rows, tags


def inject(rng, cfg, comp, bill, sched, db, arch, rows, tags):
    E = cfg.errors
    p = comp.policy
    if arch == "waiting" and not comp.waiting[0] and rng.random() < E["waiting_period_misapplied"]:
        return [(None, comp.total_billed, "waiting_period")], ["waiting_period_misapplied"]
    if arch == "accident" and not comp.waiting[0] and sched.policy_age_days < 30 and rng.random() < 0.6:
        return [(None, comp.total_billed, "waiting_period")], ["waiting_period_misapplied"]
    if comp.waiting[0] or rng.random() < cfg.clean_case_prob:
        return rows, tags
    ratio = comp.prop_ratio
    deducted = {r[0] for r in rows}

    def add(line, amt, rc, tag):
        if amt > 0:
            rows.append((line.line_id, float(rupee(amt)), rc))
            tags.append(tag)
            deducted.add(line.line_id)

    if ratio is not None and "no_proportionate_deduction" not in sched.riders:
        for cat, err in ((Category.pharmacy, "prop_on_pharmacy"), (Category.diagnostics, "prop_on_diagnostics"),
                         (Category.implants, "prop_on_implants"), (Category.consumables, "prop_on_consumables"),
                         (Category.ppe, "prop_on_consumables"), (Category.icu, "prop_on_icu")):
            if cat.value in p.associate_medical_expenses and cat != Category.icu:
                continue  # deduction is correct under this wording
            for l in bill.lines:
                if l.category == cat and l.line_id not in deducted and rng.random() < E[err]:
                    if cat == Category.consumables and l.description in PAYABLE_NOT_LISTED:
                        continue
                    add(l, l.amount * (1 - ratio), "proportionate", err)
        if p.prop_needs_differential_billing == "stated" and db == "no" and rng.random() < E["prop_without_differential_billing"]:
            for l in bill.lines:
                if l.category.value in p.associate_medical_expenses and l.line_id not in deducted:
                    add(l, l.amount * (1 - ratio), "proportionate", "prop_without_differential_billing")
    if ratio is not None and "no_proportionate_deduction" in sched.riders and rng.random() < E["rider_ignored"]:
        for l in bill.lines:
            if l.category.value in p.associate_medical_expenses and l.line_id not in deducted:
                add(l, l.amount * (1 - ratio), "proportionate", "rider_ignored")
    if rng.random() < E["non_payable_misclassified"]:
        cands = [l for l in bill.lines if l.description in PAYABLE_NOT_LISTED and l.line_id not in deducted]
        if cands:
            l = rng.choice(cands)
            add(l, l.amount, "non_payable", "non_payable_misclassified")
    # arithmetic / double
    line_rows = [i for i, (bl, a, rc) in enumerate(rows) if bl and tags[i] == "correct_deduction" and a >= 500]
    if line_rows and rng.random() < E["arithmetic_error"]:
        i = rng.choice(line_rows)
        bl, a, rc = rows[i]
        rows[i] = (bl, float(rupee(a * rng.choice([1.1, 1.2, 1.25, 1.5]))), rc)
        tags[i] = "arithmetic_error"
        line_rows.remove(i)
    if line_rows and rng.random() < E["double_deduction"]:
        i = rng.choice(line_rows)
        rows.append(rows[i])
        tags.append("double_deduction")
    # sub-limit rows are computed last, on the insurer's own line-level total
    ins_line = sum(r[1] for r in rows if r[0])
    for i, (bl, a, rc) in enumerate(rows):
        if rc == "sublimit":
            cap = comp.sublimit_cap
            if rng.random() < E["wrong_sublimit"]:
                cap, tags[i] = cap * rng.choice([0.5, 0.625, 0.75]), "wrong_sublimit"
            rows[i] = (bl, float(rupee(max(0.0, comp.total_billed - ins_line - cap))), rc)
    if comp.sublimit_cap is not None and comp.sublimit_ded == 0 and rng.random() < E["wrong_sublimit"]:
        amt = rupee(comp.total_billed - ins_line - comp.sublimit_cap * 0.6)
        if amt > 0:
            rows.append((None, float(amt), "sublimit"))
            tags.append("wrong_sublimit")
    keep = [i for i, r in enumerate(rows) if not (r[2] == "sublimit" and r[1] <= 0)]
    return [rows[i] for i in keep], [tags[i] for i in keep]


def add_copay(rng, comp, bill, sched, rows, tags, cfg):
    p = comp.policy
    if comp.waiting[0] or any(r[2] == "waiting_period" for r in rows) or not p.copay:
        return rows, tags
    base = comp.total_billed - sum(r[1] for r in rows)
    E = cfg.errors
    if comp.copay_pct > 0:
        on_billed = rupee(comp.copay_pct * comp.total_billed)
        if on_billed - rupee(comp.copay_pct * base) > 1 and rng.random() < E["copay_on_billed_not_admissible"]:
            rows.append((None, float(rupee(comp.copay_pct * comp.total_billed)), "copay"))
            tags.append("copay_on_billed_not_admissible")
        else:
            rows.append((None, float(rupee(comp.copay_pct * base)), "copay"))
            tags.append("correct_deduction")
    elif rng.random() < E["copay_not_applicable"]:
        pct = p.copay.pct or 0.1
        rows.append((None, float(rupee(pct * base)), "copay"))
        tags.append("copay_not_applicable")
    return rows, tags


def reason_text(rng, rc, comp, bill):
    t = rng.choice(REASONS[rc])
    pct = round((1 - comp.prop_ratio) * 100) if comp.prop_ratio else 0
    return t.format(cap=f"{comp.room_cap:,.0f}", pct=pct, cp=round((comp.copay_pct or 0.05) * 100),
                    cond=bill.condition_key.replace("_", " "))


class InjectorMismatch(AssertionError):
    pass


def _consistency(gold, tags, case_id):
    for v, t in zip(gold.deductions, tags):
        ok_valid = v.verdict == "valid"
        if t == "correct_deduction" and not ok_valid:
            raise InjectorMismatch(f"{case_id} {v.line_id}: correct row judged {v.verdict}")
        if t == "db_unknown" and v.verdict != "cannot_determine":
            raise InjectorMismatch(f"{case_id} {v.line_id}: db_unknown judged {v.verdict}")
        if t not in ("correct_deduction", "db_unknown") and ok_valid:
            raise InjectorMismatch(f"{case_id} {v.line_id}: injected {t} judged valid")
