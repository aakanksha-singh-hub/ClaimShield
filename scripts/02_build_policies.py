"""Step 2: write policies/<id>.yaml from parameters read out of the public wordings.

Every Clause carries a short verbatim excerpt (<= ~40 words; hard rule 4) that
`--verify` checks against the extracted PDF text in raw/text/ (grounding check),
so no clause in the rule engine is cited from memory.

Extraction method: PDF text via pdfplumber, read clause-by-clause with an AI coding assistant,
excerpts machine-grounded, then human-verified via the checklist
in each YAML. Forge (Adaption web app) is used as an independent cross-check;
see scripts/07_adaption_manual_checklist.md.

Usage:
  python scripts/02_build_policies.py           # write YAMLs
  python scripts/02_build_policies.py --verify  # grounding check only
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from claimshield.schema import Policy  # noqa: E402

TEXT = ROOT / "raw" / "text"
ACCESSED = "2026-12-09"


def C(id, excerpt, conf="verified"):
    return {"id": id, "excerpt": excerpt, "confidence": conf}


# --------------------------------------------------------------------------- #
# Arogya Sanjeevani (standard product, IRDAI 2020 standard wording)
# --------------------------------------------------------------------------- #
AS_AME_PER_WORDING = [  # "all other expenses ... with the exception of cost of medicines"
    "doctor", "surgeon", "anaesthesia", "ot", "procedure",
    "consumables", "implants", "diagnostics", "ppe",
]
AS_CONFLICTS = [
    "Proportionate deduction (Note 2 to the Hospitalization clause) applies to all expenses except "
    "medicines, i.e. also to consumables, implants/devices and diagnostics; IRDAI/HLT/REG/CIR/151/06/2020 "
    "para 4 says these may not be part of 'associate medical expenses'.",
    "Note 2 makes ICU/ICCU rates above the limit a trigger for proportionate deduction; the 2020 circular "
    "para 7 says proportionate deduction may not be applied for ICU charges.",
    "Wording does not define 'associate medical expenses' (para 3) nor exclude hospitals without "
    "differential billing (para 6).",
]


def arogya(pid, insurer, uin, url, txt, cl, ped_months, long_months, specified, extra_notes=""):
    """cl: dict of clause ids for this insurer's numbering."""
    room_x = "Room Rent, Boarding, Nursing Expenses"
    return {
        "policy_id": pid,
        "insurer": insurer,
        "product": "Arogya Sanjeevani Policy",
        "uin": uin,
        "source_url": url,
        "accessed": ACCESSED,
        "_text": txt,
        "room_cap_type": "pct_si",
        "room_cap_value": 0.02,
        "room_cap_max": 5000,
        "room_cap_clause": C(cl["room"], f"{room_x} {cl.get('room_mid', 'as provided by the Hospital / Nursing Home up to 2%')}"),
        "icu_cap_type": "pct_si",
        "icu_cap_value": 0.05,
        "icu_cap_max": 10000,
        "icu_cap_clause": C(cl["icu"], cl.get("icu_x", "Intensive Care Unit (ICU) / Intensive Cardiac Care Unit (ICCU) expenses up to 5%")),
        "proportionate_deduction": True,
        "prop_clause": C(cl["prop"], "with the exception of cost of medicines, shall be effected in the same proportion as the admissible rate per day bears to the actual rate per day"),
        "associate_medical_expenses": AS_AME_PER_WORDING,
        "prop_excluded": ["pharmacy"],
        "prop_on_icu_per_wording": True,
        "prop_needs_differential_billing": "not_stated",
        "copay": {"pct": 0.05, "trigger": "always", "exempt_accident": False, "exempt_sublimit": False,
                  "clause": C(cl["copay"], cl.get("copay_x", "subject to a Co-payment of 5% applicable to claim amount admissible and payable"))},
        "sublimits": [{
            "name": "cataract", "applies_to": "cataract", "cap_type": "pct_si", "cap_value": 0.25,
            "fixed_max": 40000, "per": "eye",
            "clause": C(cl["cataract"], cl.get("cat_x", "Cataract, subject to a limit of 25% of Sum Insured")),
        }],
        "waiting_periods": [
            {"name": "initial_30_days", "days": 30, "applies_to": [], "accident_exempt": True,
             "clause": C("Excl03 (First 30 days waiting period)", "within 30 days from the first policy commencement date shall be excluded except claims arising due to an accident")},
            {"name": "pre_existing_disease", "days": ped_months * 30, "months": ped_months, "applies_to": ["ped"], "accident_exempt": False,
             "clause": C("Excl01 (Pre-Existing Diseases)", cl.get("ped_x", f"excluded until the expiry of {ped_months} months"))},
            {"name": "specified_24_months", "days": 730, "months": 24, "applies_to": [k for k, _ in specified], "accident_exempt": True,
             "clause": C("Excl02 (Specific waiting period, 24 months list)", "; ".join(x for _, x in specified))},
            {"name": f"specified_{long_months}_months", "days": long_months * 30, "months": long_months, "applies_to": ["joint_replacement"], "accident_exempt": True,
             "clause": C(f"Excl02 (Specific waiting period, {long_months} months list)", "Treatment for joint replacement unless arising from accident")},
        ],
        "non_payable_list_ref": C(cl["nonpay"], "List I", ),
        "subsumed_list_ref": C(cl["nonpay"].replace("List I", "Lists II-IV"), "subsumed into room charges"),
        "riders": {},
        "regulatory_conflicts": AS_CONFLICTS,
        "notes": ("Standard product wording (pre-2020 proportionate clause). ICU-line proportionate deductions under this "
                  "wording are ambiguous ('all other expenses'), so the generator never places an ICU line in a case "
                  "with room-rent excess for this policy. " + extra_notes).strip(),
    }


AS_SPEC_STD = [  # (condition_key, verbatim list entry)
    ("cataract", "Cataract and age"),
    ("hernia", "Hernia of all types"),
    ("piles_fistula", "Piles, Fissures"),
    ("calculi", "Calculi in urinary system, Gall Bladder and Bile duct"),
    ("benign_ent", "Benign ENT disorder"),
]

POLICIES = [
    arogya("sbig_as", "SBI General Insurance", "SBIHLIP20180V011920",
           "https://content.sbigeneral.in/uploads/17e307c5769542a8b05d3f969bcbd9a6.pdf",
           "sbig_arogya_sanjeevani.txt",
           {"room": "cl. 4.1(i)", "icu": "cl. 4.1(ii)", "prop": "cl. 4.1 Note 2", "cataract": "cl. 4.3",
            "copay": "cl. 9.3", "nonpay": "cl. 4.7, Annexure-A List I"},
           ped_months=48, long_months=48, specified=AS_SPEC_STD,
           extra_notes="Customer Information Sheet item 6 also states: 'In case Room/ICU/ICCU rent exceeds the limits specified the claim shall be subject to the proportionate deduction.'"),
    arogya("abhi_as", "Aditya Birla Health Insurance", "ADIHLIP20170V011920",
           "https://www.adityabirlacapital.com/healthinsurance/assets/pdf/new_updated_pdf/Arogya-Sanjeevani-PW_030325.pdf",
           "abhi_arogya_sanjeevani.txt",
           {"room": "Sec. 3.I.1(i)", "icu": "Sec. 3.I.1(ii)", "prop": "Sec. 3.I.1 Note 2", "cataract": "Sec. 3.I.3",
            "copay": "cl. 6.4", "nonpay": "Sec. 3.I.7, Annexure-A List I"},
           ped_months=36, long_months=36,
           specified=[("cataract", "Cataract and age related eye ailments"), ("hernia", "Hernia of all types"),
                      ("piles_fistula", "Piles, Fissures"), ("calculi", "Calculi in urinary system"),
                      ("benign_ent", "Benign ENT disorder")]),
    arogya("iffco_as", "IFFCO-Tokio General Insurance", "IFFHLIP20161V011920",
           "https://www.iffcotokio.co.in/content/dam/iffcotokio/iffco-pdf/policy-wordings-arogya-sanjeevani-policy.pdf",
           "iffco_arogya_sanjeevani.txt",
           {"room": "cl. 4.1(i)", "icu": "cl. 4.1(ii)", "prop": "cl. 4.1 Note 2", "cataract": "cl. 4.3",
            "copay": "cl. 9.3", "nonpay": "cl. 4.7, Annexure-A List I"},
           ped_months=36, long_months=48, specified=AS_SPEC_STD,
           extra_notes="PED waiting is 36 months but the joint-replacement list is 48 months in this wording."),
    arogya("bajaj_as", "Bajaj General Insurance (formerly Bajaj Allianz) - group", "BAJHLIP21606V022021",
           "https://bajajallianz.com/download-documents/health-insurance/Health-PW/Arogya-Sanjeevani-Policy_PW.pdf",
           "bajaj_arogya_sanjeevani.txt",
           {"room": "cl. 4.1(i)", "icu": "cl. 4.1(ii)", "prop": "cl. 4.1 Note 2", "cataract": "cl. 4.3",
            "copay": "cl. 9.3", "nonpay": "cl. 4.7, Annexure-A List I",
            "room_mid": "all-inclusive as provided by the Hospital/Nursing Home up to 2%",
            "copay_x": "shall be subject to a Copayment of 5% applicable to claim"},
           ped_months=36, long_months=36, specified=AS_SPEC_STD,
           extra_notes="Group version, UIN V02 2020-21 - filed after the June 2020 circular yet still carries the pre-2020 Note 2."),
    arogya("usgi_as", "Universal Sompo General Insurance", "UNIHLIP20171V011920",
           "https://www.universalsompo.com/assets/file/arogya-sanjeevani-insurance/arogya-sanjeevani-policy-wordings.pdf",
           "usgi_arogya_sanjeevani.txt",
           {"room": "cl. D.1(i)", "icu": "cl. D.1(ii)", "prop": "cl. D.1 Note 2", "cataract": "cl. D.3",
            "copay": "cl. G.4", "nonpay": "cl. D.7, Annexure-A List I"},
           ped_months=36, long_months=36, specified=AS_SPEC_STD),
    arogya("nic_as", "National Insurance", "NICHLIP20174V011920",
           "https://Www.Bankofbaroda.In/-/media/Project/BOB/CountryWebsites/India/pdfs/1-asp-n-policy-wordings-09-10.pdf",
           "nic_arogya_sanjeevani.txt",
           {"room": "cl. 4.1(i)", "icu": "cl. 4.1(ii)", "prop": "cl. 4.1 Note 2", "cataract": "cl. 4.3",
            "copay": "cl. 9.3", "nonpay": "cl. 4.7, Annexure-A List I",
            "room_mid": "all inclusive as provided by the Hospital / Nursing Home up to 2%",
            "copay_x": "subject to a Copayment of 5%, applicable to claim amount admissible and payable",
            "ped_x": "excluded until the expiry of 48 (forty eight) months of continuous coverage"},
           ped_months=48, long_months=48, specified=AS_SPEC_STD),
]

# --------------------------------------------------------------------------- #
# New India Mediclaim (retail; post-2020 proportionate clause)
# --------------------------------------------------------------------------- #
POLICIES.append({
    "policy_id": "nia_mediclaim",
    "insurer": "The New India Assurance Co.",
    "product": "New India Mediclaim Policy",
    "uin": "NIAHLIP25040V082425",
    "source_url": "https://s3.ap-south-1.amazonaws.com/ditto-partners/New_India_Assurance_Mediclaim_Policy_Wording_721acc9b02.pdf",
    "accessed": ACCESSED,
    "_text": "nia_mediclaim_v08.txt",
    "room_cap_type": "pct_si", "room_cap_value": 0.01, "room_cap_max": None,
    "room_cap_clause": C("cl. 3.1(a)", "Nursing (Including Injection / Drugs and Intra venous fluid administration expenses), not exceeding 1% of the Sum Insured per day"),
    "icu_cap_type": "pct_si", "icu_cap_value": 0.02, "icu_cap_max": None,
    "icu_cap_clause": C("cl. 3.1(b)", "Monitor and Pulse Oxymeter expenses not exceeding 2% of the Sum Insured per day"),
    "proportionate_deduction": True,
    "prop_clause": C("cl. 3.2", "Proportionate Deduction is applicable on the Associate Medical Expenses, if the Insured Person opts for a higher Room than his eligible category"),
    "associate_medical_expenses": ["doctor", "surgeon", "anaesthesia", "ot", "procedure"],
    "ame_clause": C("cl. 2.48", "Professional fees of Surgeon, Anaesthetist, Consultant, Specialist; Anaesthesia, Operating Theatre Charges and Procedure Charges"),
    "prop_excluded": ["pharmacy", "consumables", "implants", "diagnostics", "ppe"],
    "prop_on_icu_per_wording": False,
    "prop_needs_differential_billing": "stated",
    "db_clause": C("cl. 3.2", "shall also not be applied in respect of Hospitals which do not follow differential billing"),
    "copay": {"pct": 0.20, "trigger": "zone_mismatch", "exempt_accident": True, "exempt_sublimit": True,
              "clause": C("cl. 5.29-5.30", "Co-Pay shall also not be applicable for Illness or Treatments having sub-limit")},
    "sublimits": [{
        "name": "cataract", "applies_to": "cataract", "cap_type": "pct_si", "cap_value": 0.20,
        "fixed_max": 50000, "per": "eye",
        "clause": C("cl. 3.3", "shall not exceed 20% of the Sum Insured subject to a maximum of Rs. 50,000"),
    }],
    "waiting_periods": [
        {"name": "initial_30_days", "days": 30, "applies_to": [], "accident_exempt": True,
         "clause": C("cl. 4.3 (Excl03)", "within 30 days from the first policy commencement date shall be excluded except claims arising due to an accident")},
        {"name": "pre_existing_disease", "days": 1080, "months": 36, "applies_to": ["ped"], "accident_exempt": False,
         "clause": C("cl. 4.1 (Excl01)", "excluded until the expiry of 36 months of continuous coverage")},
        {"name": "specified_90_days", "days": 90, "applies_to": ["diabetes", "hypertension", "cardiac"], "accident_exempt": True,
         "clause": C("cl. 4.2(i) (Excl02)", "Diabetes Mellitus 2. Hypertension 3. Cardiac Conditions")},
        {"name": "specified_24_months", "days": 730, "months": 24,
         "applies_to": ["cataract", "hernia", "piles_fistula", "calculi", "benign_ent"], "accident_exempt": True,
         "clause": C("cl. 4.2(ii) (Excl02)", "Cataract and age-related eye ailments; Hernia of all types; Piles, Fissures and Fistula in anus; Stones in Urinary system; Benign ear, nose, throat disorders")},
        {"name": "specified_36_months", "days": 1080, "months": 36, "applies_to": ["joint_replacement"], "accident_exempt": True,
         "clause": C("cl. 4.2(iii) (Excl02)", "Joint Replacement due to Degenerative Condition")},
    ],
    "non_payable_list_ref": C("cl. 5.27, Annexure-II List I", "List-I of Annexure-II"),
    "subsumed_list_ref": C("cl. 5.27, Annexure-II Lists II-IV", "List-II, List-III and List-IV of Annexure-II"),
    "riders": {"no_proportionate_deduction": C("cl. 3.13 (Optional Cover I)", "Clause 3.2 stands deleted for the members covered in the Policy as stated in the Schedule")},
    "regulatory_conflicts": [],
    "notes": "Post-2020 wording: defines associate medical expenses, excludes pharmacy/consumables, implants/devices, diagnostics, and hospitals without differential billing. Co-pay applies only when a Zone 2 insured is treated in Zone 1 (20%), not for accident hospitalisation or sub-limited treatments.",
})

# --------------------------------------------------------------------------- #
# Oriental Mediclaim (retail)
# --------------------------------------------------------------------------- #
POLICIES.append({
    "policy_id": "oic_mediclaim",
    "insurer": "The Oriental Insurance Co.",
    "product": "Mediclaim Insurance Policy (Individual)",
    "uin": "OICHLIP446V032021",
    "source_url": "https://ditto-partners.s3.ap-south-1.amazonaws.com/Oriental+Insurance/Mediclaim+Insurance+Policy-Policy+Wording.pdf",
    "accessed": ACCESSED,
    "_text": "oic_mediclaim.txt",
    "room_cap_type": "pct_si", "room_cap_value": 0.01, "room_cap_max": None,
    "room_cap_clause": C("Sec. 1.A(a)", "Room, Boarding and Nursing Expenses as provided by Not exceeding 1 % of the Sum Insured per day"),
    "icu_cap_type": "pct_si", "icu_cap_value": 0.02, "icu_cap_max": None,
    "icu_cap_clause": C("Sec. 1.A(b)", "Intensive Care Unit (ICU) expenses as provided by the Not exceeding 2% of the Sum Insured per day"),
    "proportionate_deduction": True,
    "prop_clause": C("Conditions: Proportionate Clause", "shall bear a rateable proportion of the total & specified Associated Medical Expenses"),
    "associate_medical_expenses": ["doctor", "surgeon", "anaesthesia", "ot", "procedure"],
    "ame_clause": C("Conditions: Associated Medical Expenses", "Doctor's fees / Consultant fees/RMO fees"),
    "prop_excluded": ["pharmacy", "consumables", "implants", "diagnostics", "ppe"],
    "prop_on_icu_per_wording": False,
    "prop_needs_differential_billing": "not_stated",
    "copay": {"pct": None, "trigger": "opted", "exempt_accident": False, "exempt_sublimit": False,
              "clause": C("Voluntary Co-payment (Optional) ii", "the insured shall bear 10% / 20% (as opted by him) of each and every admissible claim")},
    "sublimits": [],
    "waiting_periods": [
        {"name": "initial_30_days", "days": 30, "applies_to": [], "accident_exempt": True,
         "clause": C("cl. 4.3 (Excl03)", "30 day waiting period")},
        {"name": "pre_existing_disease", "days": 1440, "months": 48, "applies_to": ["ped"], "accident_exempt": False,
         "clause": C("Excl01 (Pre-existing Diseases)", "excluded until the expiry of 48 months of continuous coverage")},
        {"name": "specified_90_days", "days": 90, "applies_to": ["diabetes", "hypertension"], "accident_exempt": True,
         "clause": C("Excl02 (f) xvii-xviii", "Hypertension. 90 days")},
        {"name": "specified_1_year", "days": 365, "applies_to": ["benign_ent"], "accident_exempt": True,
         "clause": C("Excl02 (f) i", "Benign ENT disorders and surgeries")},
        {"name": "specified_2_years", "days": 730,
         "applies_to": ["cataract", "hernia", "piles_fistula", "calculi"], "accident_exempt": True,
         "clause": C("Excl02 (f) iii, vii, x, xi, xiii, xiv", "Surgery of hernia. 2 years")},
    ],
    "non_payable_list_ref": C("Annexure I List I", "List I- Items for which coverage is not available in the policy"),
    "subsumed_list_ref": C("Annexure I Lists II-IV", "List II- Items that are to be subsumed into Room Charges"),
    "riders": {},
    "regulatory_conflicts": [
        "Hospitalisation benefit table note (Sec. 1.A) makes 'all related expenses (c and d), except for medicine / pharmacy bills and body implants' follow the entitled room category, i.e. includes diagnostics and consumables, while the Proportionate Clause excludes consumables and diagnostics - internal inconsistency; engine follows the specific Proportionate Clause.",
        "Proportionate Clause does not exclude hospitals without differential billing (2020 circular para 6).",
    ],
    "notes": "Retail mediclaim with an explicit associated-medical-expenses list (incl. nursing/injection charges, which ClaimShield bills inside the room line). No cataract sub-limit in this wording. Calculi maps to 'Surgery of gallbladder and bile duct' / 'genito-urinary system' (2 years).",
})


# --------------------------------------------------------------------------- #
def norm(s: str) -> str:
    s = s.lower().replace("’", "'").replace("‘", "'")
    s = re.sub(r"[^a-z0-9%]+", "", s)
    return s.replace("l", "i")  # pdf OCR confuses l/I/1 in a few wordings


def clauses(obj, path=""):
    if isinstance(obj, dict):
        if "excerpt" in obj and "id" in obj:
            yield path, obj
        for k, v in obj.items():
            yield from clauses(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from clauses(v, f"{path}[{i}]")


def verify(p: dict) -> list[str]:
    text = norm((TEXT / p["_text"]).read_text())
    bad = []
    for path, c in clauses(p):
        parts = [x.strip() for x in c["excerpt"].split(";")]
        for part in parts:
            if norm(part) not in text:
                bad.append(f"{p['policy_id']}{path}: NOT FOUND -> {part!r}")
    return bad


CHECKLIST = {
    "uin_matches_pdf_cover": False,
    "room_and_icu_caps_match": False,
    "proportionate_clause_and_ame_match": False,
    "copay_rule_matches": False,
    "sublimits_match": False,
    "waiting_periods_match": False,
    "clause_ids_match_numbering": False,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", action="store_true")
    a = ap.parse_args()
    all_bad = []
    for p in POLICIES:
        bad = verify(p)
        all_bad += bad
        n = sum(1 for _ in clauses(p))
        print(f"{p['policy_id']:16s} clauses={n:2d} grounded={n - len({b.split(':')[0] for b in bad}):2d}")
        if a.verify:
            continue
        out = {k: v for k, v in p.items() if not k.startswith("_")}
        out["verification_checklist"] = CHECKLIST
        Policy.model_validate(out)  # schema check
        dest = ROOT / "policies" / f"{p['policy_id']}.yaml"
        header = (f"# {p['insurer']} - {p['product']} (UIN {p['uin']})\n"
                  f"# Source: {p['source_url']} (accessed {ACCESSED}). Parameters + short excerpts only.\n"
                  f"# HUMAN: open the PDF, check each item, flip verification_checklist entries to true.\n")
        dest.write_text(header + yaml.safe_dump(out, sort_keys=False, allow_unicode=True, width=110))
    for b in all_bad:
        print("  ", b)
    print("GROUNDING:", "PASS" if not all_bad else f"{len(all_bad)} excerpt(s) not found")
    sys.exit(1 if all_bad else 0)


if __name__ == "__main__":
    main()
