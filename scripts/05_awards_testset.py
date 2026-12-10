"""Step 5: real-world test set from Insurance Ombudsman awards (GIC compilations, 2012-13 and 2015-16).

Each case below was read by hand from the award text (raw/awards/, never released) and encoded as:
policy terms quoted or paraphrased in the award, the bill heads and deductions the award itemises, and the
Ombudsman's decision per deduction as gold. Pseudonymised: no complainant names, addresses, policy or complaint
numbers, dates or hospital names are kept; provenance is the compilation + segment index only.

Gold mapping: Ombudsman upheld deduction -> valid (recoverable 0); set aside in full -> invalid; set aside in part
-> partially_valid (recoverable = amount ordered). Where the award fixes the verdict but not the exact rupees for a
line (or the total), rupee_exact / total_exact = False and that figure is left out of rupee scoring.
Where the award names no clause for a deduction, cite_scored = False.

Run:  python scripts/05_awards_testset.py      -> data/awards/awards.jsonl, awards_sft.jsonl, awards_cards.md
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from claimshield.prompts import OUTPUT_SPEC, SYSTEM, grievance  # noqa: E402
from claimshield.schema import (Audit, Bill, BillLine, Case, Deduction, DeductionVerdict, Schedule,  # noqa: E402
                                Settlement)

OUT = ROOT / "data" / "awards"
NA = None  # amount not itemised in the award


def A(id, src, insurer, product, si, days, diag, room, db, terms, lines, deds, claimed, paid, copay=0.0,
      total=None, total_exact=True, facts=(), note=""):
    return dict(id=id, src=src, insurer=insurer, product=product, si=si, days=days, diag=diag, room=room, db=db,
                terms=terms, lines=lines, deds=deds, claimed=claimed, paid=paid, copay=copay, total=total,
                total_exact=total_exact, facts=list(facts), note=note)


def D(bill, amount, reason, verdict, rec, cid, expl, slice_, exact=True, cite=True):
    return dict(bill=bill, amount=amount, reason=reason, verdict=verdict, rec=rec, cid=cid, expl=expl,
                slice=slice_, exact=exact, cite=cite)


NIA, NIC, OIC, UIIC = ("The New India Assurance Co. Ltd.", "National Insurance Co. Ltd.",
                       "The Oriental Insurance Co. Ltd.", "United India Insurance Co. Ltd.")
ROOM1 = "[cl. 2.1] Room, boarding & nursing expenses as provided by the hospital not exceeding 1% of sum insured " \
        "(excluding cumulative bonus) per day or actual, whichever is less."
NOTE_ENT = "[cl. 2.3/2.4 Note] Amounts payable under 2.3 (surgeon, anaesthetist, consultant fees) and 2.4 " \
           "(anaesthesia, OT, medicines, diagnostics etc.) shall be at the rate applicable to the entitled room " \
           "category; if a room with higher rent is opted, these charges are limited to the charges applicable " \
           "to the entitled category."
PROP_ALL = "In case of admission to a room/ICU/ICCU at rates exceeding the aforesaid limits, the reimbursement of " \
           "all other expenses incurred at the hospital, with the exception of cost of medicines, shall be " \
           "effected in the same proportion as the admissible rate per day bears to the actual rate per day."
RC = "expenses that are not reasonable and customary (the standard charges for the specific provider, consistent " \
     "with prevailing charges in the geographical area for similar services) are not payable."

CASES = [
    A("AW01", "mediclaim_2015_16_apr_sep#0047", NIA, "Mediclaim Policy", 200000, 5,
      "Swine flu (H1N1); hospital converted the room into an ICU isolation room under government swine-flu "
      "instructions (hospital letter on file)", ("ICU isolation room", 4000, 0), "unknown",
      [ROOM1, "[cl. 2.2] Intensive care unit expenses not exceeding 2% of sum insured per day.",
       NOTE_ENT + " (The policy does not define 'entitled category'.)"],
      [("icu", "ICU isolation room charges", 20000, 5), ("non_medical", "Registration charges", 300, None),
       ("non_medical", "Pulse oximeter charges", 300, None), ("non_medical", "Service charges", 2392, None),
       ("other", "Doctor, nursing, investigations, medicines", 38516, None)],
      [D(1, 33557, "Room rent above 1% of SI (Rs 2,000/day) and other charges paid at entitled room category "
                   "(cl. 2.1, Note to 2.3 & 2.4)", "invalid", 33557, "cl. 2.2",
         "The room was an ICU isolation room required for swine-flu treatment; the claim must be assessed as an "
         "ICU stay, so the room-rent cap and the entitled-category reduction do not apply.", "icu_room_cap",
         cite=False),
       D(2, 300, "Registration charges not payable", "valid", 0, "", "Registration charges are not payable.",
         "non_payable", cite=False),
       D(3, 300, "Pulse oximeter charges not payable", "valid", 0, "", "Upheld as not payable.", "non_payable",
         cite=False),
       D(4, 2392, "Service charges not payable", "valid", 0, "", "Service charges are not payable.",
         "non_payable", cite=False)],
      61508, 24959, total=33557,
      note="ICU cap clause (cl. 2.2) is the standard Mediclaim 2007 wording, not quoted in the award "
           "(confidence: uncertain)."),

    A("AW02", "mediclaim_2015_16_apr_sep#0061", NIC, "Group Mediclaim Policy", None, 6,
      "Carcinoma prostate; robotic-assisted radical prostatectomy", ("private room (rate above limit)", 0, 0),
      "unknown",
      ["[Room rent] Room charges limited to Rs 2,500 per day; all other related expenses except medicines are "
       "reduced in proportion when a room above the limit is taken.",
       "[cl. 2] Customary & reasonable: " + RC],
      [("pharmacy", "Medicines", 64851, None),
       ("other", "Room, robotic surgery and other hospital charges", 481170, None)],
      [D(2, 440221, "Robotic-assisted surgery not customary & reasonable (cl. 2)", "partially_valid", 229168,
         "cl. 2", "Choice of robotic surgery is the treating surgeon's; the customary & reasonable clause "
         "cannot exclude it. Only the room-rent limit and proportionate reduction of related expenses apply.",
         "reasonable_customary", exact=False)],
      546021, 105800, total=229168, total_exact=False,
      note="Award computes admissible Rs 3,32,168 (medicines 64,851; room 17,500; other charges after proportionate "
           "reduction 2,49,817); actual room rate not stated, so the rupee figure is not derivable from the input."),

    A("AW03", "mediclaim_2015_16_apr_sep#0069", NIA, "Mediclaim Policy", None, 7, "Hysterectomy",
      ("private room (above entitlement)", 0, 0), "unknown",
      [ROOM1,
       "[cl. 3.1 Note] The note on proportionate reduction for a higher room applies to expenses under "
       "cl. 3.1(a) and 3.1(b) only.",
       "[cl. 3.1(d)] Other hospital expenses listed under cl. 3.1(d)."],
      [("room", "Room charges", NA, 7), ("other", "Charges under cl. 3.1(a) & (d) (proportionately reduced)", NA, None),
       ("doctor", "Assistant doctor's fee", 7000, None), ("other", "Emergency visit charges", 1000, None),
       ("non_medical", "Items classed as non-medical by insurer (not itemised)", 1505, None),
       ("other", "Other charges", NA, None)],
      [D(1, 1200, "Excess room rent above entitlement (cl. 2.1)", "valid", 0, "cl. 2.1",
         "Room rent above the policy limit is not payable.", "room_cap"),
       D(2, 4312, "Proportionate deduction under cl. 3.1(a) & (d)", "invalid", 4312, "cl. 3.1 Note",
         "The proportionate note applies only to cl. 3.1(a) and (b); deducting from 3.1(d) items is wrong.",
         "proportionate"),
       D(3, 7000, "Assistant doctor's fee: medical necessity not shown", "valid", 0, "",
         "Necessity of an assistant was not proved when the treating doctor was herself a specialist.", "other",
         cite=False),
       D(4, 1000, "Emergency visit charges not covered", "valid", 0, "", "Beyond the scope of the policy.",
         "other", cite=False),
       D(5, 1505, "Non-medical items", "invalid", 1505, "",
         "The insurer never identified which items were non-medical, so the deduction is unsupported.",
         "non_payable", cite=False)],
      104420, None, total=5817,
      note="Amount paid not stated in the award; shown as claimed minus listed deductions."),

    A("AW04", "mediclaim_2015_16_apr_sep#0166", NIA, "Mediclaim Policy", 200000, 3,
      "Heart block; pacemaker implant", ("room", 1100, 0), "unknown",
      ["[cl. 3.1(d)] Room rent, boarding and nursing not exceeding 1% of sum insured per day; ICU/ICCU not "
       "exceeding 2% of sum insured per day. " + PROP_ALL],
      [("room", "Bed charges (3 days)", 3300, 3), ("doctor", "Doctor's fees", 24575, None),
       ("other", "OT & investigation charges", 68910, None), ("non_medical", "Non-medical items", 747, None),
       ("other", "Pacemaker, medicines and other charges", 127468, None)],
      [D(1, 3900, "Room rent above entitled 1% of SI (Rs 2,000/day)", "invalid", 3900, "cl. 3.1(d)",
         "The bill shows Rs 3,300 for 3 days (Rs 1,100/day), within the Rs 2,000/day limit; no room-rent "
         "deduction applies.", "room_cap"),
       D(2, 5898, "As per entitled room category", "invalid", 5898, "cl. 3.1(d)",
         "Room rent is within the limit, so no proportionate reduction applies to doctor's fees.",
         "proportionate"),
       D(3, 16538, "As per entitled room category", "invalid", 16538, "cl. 3.1(d)",
         "Room rent is within the limit, so no proportionate reduction applies to OT and investigations.",
         "proportionate"),
       D(4, 747, "Non-medical expenses", "valid", 0, "", "Non-medical items are not payable.", "non_payable",
         cite=False)],
      225000, 197917, total=26336),

    A("AW05", "mediclaim_2015_16_apr_sep#0271", NIA, "Individual Mediclaim Policy", None, 9,
      "Fistula in ano, severe anaemia, oesophageal ulcer", ("4-bedded ward (general ward full)", 0, 0), "no",
      ["[cl. 2.1] Room rent not exceeding 1% of sum insured per day (insurer states eligibility Rs 2,500/day).",
       "[cl. 2.1(a)&(b)] " + PROP_ALL],
      [("room", "Room rent", NA, 9), ("diagnostics", "Investigations, tests and consultation charges", NA, None),
       ("other", "Medicines and other charges", NA, None)],
      [D(1, 15340, "Excess room rent above entitlement", "valid", 0, "cl. 2.1",
         "Room rent above the limit is not payable (accepted by the insured).", "room_cap"),
       D(2, 32435, "Other charges paid at entitled room category rates (cl. 2.1(a)&(b))", "invalid", 32435,
         "cl. 2.1(a)&(b)", "Hospital certified that all charges other than room rent are the same for every "
         "ward category, so no proportionate reduction is justified.", "prop_no_differential_billing")],
      80511, 32736, total=32435,
      facts=["Hospital certificate: imaging, lab, doctor's fee and blood bank charges are the same for the general "
             "ward and the 4-bedded ward."]),

    A("AW06", "mediclaim_2015_16_apr_sep#0293", "ICICI Lombard General Insurance Co. Ltd.",
      "Group Mediclaim Policy (employer group)", None, None, "Surgery; discharged with drain and stitches",
      ("single room (minimum tariff)", 0, 0), "unknown",
      ["[Room rent] Room rent up to 1.5% of sum insured per day. No other head of expense is capped.",
       "[cl. 2] Nursing expenses reimbursed subject to specific recommendation of the treating physician that the "
       "disease requires utmost care by a nurse.",
       "[Non-medical] Non-medical items are not payable."],
      [("room", "Room charges", NA, None),
       ("other", "OT, anaesthetist, consultation and surgeon charges", NA, None),
       ("non_medical", "Non-medical items", 1217, None),
       ("nursing", "Nursing at home for one week (discharge summary advises nursing care at home)", 14000, None)],
      [D(4, 14000, "Home nursing charges not payable", "invalid", 14000, "cl. 2",
         "The discharge summary recommends nursing care at home, which the policy reimburses.", "other"),
       D(1, 24985, "Excess room charges and proportionate expenses (higher room category)", "partially_valid",
         18735, "Room rent", "The 1.5% cap applies to room rent only; applying it to OT, anaesthetist, consultation "
         "and surgeon charges is not supported by the policy.", "proportionate", cite=False),
       D(3, 1217, "Non-medical items", "valid", 0, "Non-medical", "Non-medical items are not payable.",
         "non_payable", cite=False)],
      None, None, total=32735),

    A("AW07", "mediclaim_2015_16_apr_sep#0239", OIC, "Happy Family Floater Policy", None, 1, "Cataract surgery",
      ("day care", 0, 0), "unknown",
      ["[cl. 10] Any expenses which are not reasonable, customary and necessary are to be borne by the insured.",
       "[Co-payment] 10% co-payment on admissible claims."],
      [("procedure", "Cataract surgery (hospital bill)", 53721, None)],
      [D(1, 18200, "Restricted to GIPSA PPN package rate (cl. 10)", "invalid", 18200, "cl. 10",
         "The GIPSA package was not part of the policy schedule or terms, so it cannot limit the claim; only "
         "co-payment applies to the recovered amount.", "reasonable_customary"),
       D(1, 3552, "Other deductions (not disputed before the Ombudsman)", "valid", 0, "", "Not disputed.", "other",
         cite=False)],
      53721, 31969, copay=1820, total=16380,
      facts=["Details of the GIPSA PPN package were not incorporated in the policy schedule or terms given to the "
             "insured."]),

    A("AW08", "mediclaim_2012_13_chennai#0340", "Insurer (not named in synopsis)", "Mediclaim Policy", 200000, None,
      "Acute appendicitis with gangrenous omentum", ("room above limit", 0, 0), "unknown",
      ["[Room rent] Room rent and nursing limited to 2% of sum insured, maximum Rs 4,000 per day.",
       "[Schedule condition] All expenses relating to hospitalisation will be considered in proportion to the room "
       "rent stated in the policy (stated in the schedule and the terms).",
       "[Conditions A-G] Head-wise sub-limits on hospital stay, surgeon fees and other treatment charges; expenses "
       "must be reasonable and necessary."],
      [("other", "Hospital bill (cashless Rs 45,000 + reimbursement claim Rs 82,556)", 127556, None)],
      [D(1, 38806, "Room rent limit; other expenses in proportion to room rent; head-wise sub-limits",
         "valid", 0, "Schedule condition", "The proportionate condition is stated in the schedule and the terms, "
         "so settlement per those conditions is in order.", "proportionate", cite=False)],
      127556, 88750, total=0),

    A("AW09", "mediclaim_2012_13_delhi#0374", NIA, "Mediclaim Policy", 300000, None,
      "Acute cardiac symptoms; admitted for investigation", ("room above 1% of SI", 0, 0), "unknown",
      [ROOM1, NOTE_ENT],
      [("room", "Room charges", NA, None), ("diagnostics", "Diagnostic charges", NA, None),
       ("other", "Other charges", NA, None)],
      [D(2, 13948, "Proportionate charges for higher room (cl. 2.1, 2.4)", "invalid", 13948, "cl. 2.3/2.4 Note",
         "Diagnostic charges do not depend on the room occupied, so no entitled-category reduction applies.",
         "prop_on_diagnostics"),
       D(1, 12918, "Room rent above entitlement and other deductions", "valid", 0, "cl. 2.1",
         "Not set aside by the Ombudsman.", "room_cap")],
      54925, 28059, total=13948),

    A("AW10", "mediclaim_2012_13_delhi#0400", NIA, "Mediclaim Policy", None, None, "Hospitalisation",
      ("lowest room category available: Rs 4,000/day", 4000, 0), "unknown", [ROOM1, NOTE_ENT],
      [("other", "Hospital bill", 123957, None)],
      [D(1, 48891, "Deductions with reference to room rent and other heads", "partially_valid", 35755,
         "cl. 2.3/2.4 Note", "The lowest room available in the hospital was Rs 4,000/day, so deductions linked to "
         "room rent are not justified; the remaining deductions stand.", "proportionate", cite=False)],
      123957, 75066, total=35755),

    A("AW11", "mediclaim_2012_13_delhi#0412", NIA, "Mediclaim Policy", 500000, 2, "Shoulder surgery",
      ("room billed Rs 12,500/day; hospital subsidy on room rent", 12500, 0), "unknown", [ROOM1, NOTE_ENT],
      [("room", "Room rent (2 days, before hospital subsidy)", 25000, 2),
       ("other", "Consultation, pharmacy and other charges", 30303, None)],
      [D(1, 16200, "Room rent above Rs 5,000/day; consultation, pharmacy etc. reduced on room-rent basis",
         "invalid", 16200, "cl. 2.1", "After the hospital's subsidy the room rent actually paid was below 1% of "
         "sum insured, so the entire claim is payable.", "room_cap")],
      55303, 39103, total=16200,
      facts=["Hospital allowed a subsidy on room rent; room rent actually paid by the insured was below Rs "
             "5,000/day."]),

    A("AW12", "mediclaim_2012_13_delhi#0436", NIA, "Mediclaim Policy", 350000, None, "Inguinal hernia repair",
      ("room above entitlement", 0, 0), "unknown", [ROOM1, NOTE_ENT],
      [("other", "Hospital bill", 129771, None)],
      [D(1, 29375, "Expenses reduced proportionately to entitled room category", "partially_valid", 21474,
         "cl. 2.3/2.4 Note", "The policy pays the charges applicable to the entitled room category, not a "
         "proportionate cut of all expenses.", "proportionate")],
      129771, 100396, total=21474),

    A("AW13", "mediclaim_2012_13_delhi#0496", NIA, "Mediclaim Policy", 400000, None,
      "Carcinoma left breast (diagnosed after sum insured was raised from Rs 1 lakh to Rs 4 lakh)",
      ("room", 0, 0), "unknown",
      [ROOM1, "[PED] Enhanced sum insured does not apply to a disease that existed before the enhancement."],
      [("room", "Room rent", NA, None)],
      [D(1, 3200, "Room rent limited to Rs 1,000/day (1% of earlier SI) - pre-existing disease", "invalid", 3200,
         "PED", "The cancer was detected when the sum insured was already Rs 4 lakh, so it was not pre-existing "
         "for the enhancement.", "waiting_period", cite=False)],
      None, None, total=3200,
      facts=["Insurer alleges carcinoma in 2001; the Ombudsman found the cancer was first detected after the "
             "enhancement."]),

    A("AW14", "mediclaim_2012_13_kolkata#0605", OIC, "Happy Family Floater Policy", 600000, 9,
      "Left renal carcinoma; radical nephrectomy; 2 days in Surgical ICU (SCU)", ("SCU", 0, 6850), "unknown",
      ["[cl. 1.2(a)] Room rent up to 1% of sum insured per day; ICU up to 2% of sum insured per day.",
       "[cl. 4.16, 4.17, 4.25] Listed exclusions / non-admissible items."],
      [("icu", "SCU (surgical ICU) bed charges, 2 days", 13700, 2), ("other", "Other hospital charges", 497656, None)],
      [D(1, 1700, "Bed charges above 1% of SI (Rs 6,000/day)", "invalid", 1700, "cl. 1.2(a)",
         "SCU is a surgical intensive care unit: the ICU limit of 2% of SI (Rs 12,000/day) applies, above the "
         "Rs 6,850/day billed.", "icu_cap"),
       D(2, 12817, "Inadmissible items (cl. 4.16, 4.17, 4.25)", "valid", 0, "cl. 4.16, 4.17, 4.25",
         "Other deductions are as per policy terms.", "non_payable", cite=False)],
      511356, 496839, total=1700,
      note="Insurer stated total deductions Rs 14,407; claimed minus paid is Rs 14,517 (used here)."),

    A("AW15", "mediclaim_2012_13_kolkata#0609", NIC, "Individual Mediclaim Policy", 52500, 4,
      "Gastritis (treated conservatively)", ("room", 1500, 0), "unknown",
      ["[Room rent] Room rent up to 1% of sum insured per day, overall up to 25% of sum insured.",
       "[Doctor's fee] Doctor's fees up to 25% of sum insured.",
       "[Other heads] Other expenses up to 50% of sum insured; registration charges and glucometer are not "
       "payable; only expenses related to the ailment are payable."],
      [("room", "Room rent (4 days)", 6000, 4), ("doctor", "Doctor's fees", 4800, None),
       ("other", "Other heads (service charge 630, tests 3,070, glucometer 793, others)", 8656, None)],
      [D(1, 3900, "Room rent beyond 1% of SI per day", "valid", 0, "Room rent",
         "Room rent is limited to 1% of SI per day for 4 days.", "room_cap"),
       D(2, 2700, "Doctor's fee restricted to average fees in this grade of hospital", "invalid", 2700,
         "Doctor's fee", "Doctor's fees are within the 25% of SI head limit; no policy basis for an 'average "
         "fee' cut.", "reasonable_customary"),
       D(3, 4492, "Service charge, tests not related to gastritis, glucometer", "valid", 0, "Other heads",
         "Registration charges, glucometer and unrelated tests are not payable.", "non_payable")],
      19456, 8364, total=2700,
      note="Sum insured derived from the award's eligibility table (25% of SI = Rs 13,125)."),

    A("AW16", "mediclaim_2012_13_kolkata#0619", NIA, "Janata Mediclaim Policy", None, 6,
      "Acute LRTI, UTI with sepsis (admitted unconscious)", ("room", 0, 0), "unknown",
      ["[Schedule of charges] Doctor visit charges Rs 350 per day irrespective of the number of visits.",
       "[cl. 2.3] Other medical expenses of the hospitalisation are payable.",
       "[cl. 2.7] Ambulance charges are payable under the policy conditions.",
       "[cl. 4.4.22] Excludes charges not related to the admission."],
      [("doctor", "Consultant fees", 4200, 6), ("other", "Emergency management charges", 500, None),
       ("other", "Ambulance charges", 700, None)],
      [D(1, 2100, "Doctor fees above Rs 350/day schedule", "valid", 0, "Schedule of charges",
         "Visit charges are Rs 350/day irrespective of visits; 6 days x Rs 350 was paid.", "sublimit"),
       D(2, 500, "Emergency management charges not payable (cl. 4.4.22)", "invalid", 500, "cl. 2.3",
         "Emergency management is part of the hospitalisation charges payable under cl. 2.3.", "other"),
       D(3, 700, "Ambulance not payable - patient not in emergency ward or ICU (cl. 2.7)", "invalid", 700, "cl. 2.7",
         "Ambulance charges are admissible under the condition.", "other")],
      None, None, total=1200),

    A("AW17", "mediclaim_2012_13_kolkata#0628", NIA, "Mediclaim Policy", 200000, 2,
      "Right direct inguinal hernia repair", ("room", 4500, 0), "unknown",
      ["[cl. 2.1] Room charges up to 1% of sum insured per day.",
       "[Exclusions] RMO charges are not listed as an exclusion; medicines need a prescription and bills; "
       "consultation needs a prescription; extra cot and photocopies are not payable."],
      [("room", "Bed charges (2 days)", 9000, 2), ("doctor", "RMO charges (day 1)", 500, None),
       ("doctor", "RMO charges", 525, None), ("other", "Items listed as non-admissible incl. consultation bills",
                                                    2613.4, None),
       ("non_medical", "Extra cot", 1300, None), ("pharmacy", "Pre/post medicines without prescription", 974, None),
       ("non_medical", "Photocopies", 21, None)],
      [D(2, 500, "RMO charge not payable", "invalid", 500, "Exclusions",
         "RMO charges are in the hospital bill and not excluded by the policy.", "non_payable", cite=False),
       D(1, 5000, "Room charge above 1% of SI (Rs 2,000/day x 2)", "valid", 0, "cl. 2.1",
         "Not disputed; within policy terms.", "room_cap"),
       D(4, 2613.4, "Non-admissible items", "partially_valid", 500, "Exclusions",
         "One doctor's consultation (Rs 500) is supported by prescription and bill; the rest is not payable.",
         "non_payable", cite=False),
       D(3, 525, "RMO charge not payable", "invalid", 525, "Exclusions",
         "RMO charges are not excluded by the policy.", "non_payable", cite=False),
       D(5, 1300, "Extra cot not payable", "valid", 0, "Exclusions", "Not payable.", "non_payable", cite=False),
       D(6, 974, "Medicines without proper advice", "valid", 0, "Exclusions",
         "No prescription or original bills.", "non_payable", cite=False),
       D(7, 21, "Photocopy charges", "valid", 0, "Exclusions", "Not payable.", "non_payable", cite=False)],
      49044, 38111, total=1525),

    A("AW18", "individual_mediclaim_2015_16#0233", NIA, "Mediclaim Policy 2007", 300000, 1,
      "Glaucoma with retinal breaks; trabeculectomy and retinal laser", ("day care", 0, 0), "unknown",
      ["[cl. 3.35] Customary & reasonable: " + RC,
       "[Post-hospitalisation] Items already included in the final hospital bill are not paid again."],
      [("procedure", "Procedure charges", NA, None), ("other", "Dressing charges (post-hospitalisation)", 1500, None),
       ("other", "Other charges", NA, None)],
      [D(2, 1500, "Dressing charges for post-hospitalisation", "valid", 0, "",
         "Dressing was already included in the final hospital bill.", "other", cite=False),
       D(1, 4000, "Procedural charges above customary & reasonable (cl. 3.35)", "invalid", 4000, "cl. 3.35",
         "No standard fees for the provider or rate charts were shown; the deduction has no basis.",
         "reasonable_customary")],
      29400, 23900, total=4000),

    A("AW19", "individual_mediclaim_2015_16#0250", "Apollo Munich Health Insurance Co. Ltd.", "Health policy",
      None, 11, "Hepatitis E with anorexia and right hypochondriac pain", ("room", 0, 0), "unknown",
      ["[cl. 1.54] Reasonable & customary charges means the standard charges for the specific provider, "
       "consistent with prevailing charges in the geographical area for identical or similar services, taking "
       "into account the nature of the illness."],
      [("room", "Room charges", NA, 11), ("doctor", "Consultation fees", NA, None), ("other", "Other charges", NA, None)],
      [D(1, 9200, "Room charges for last 4 days - no active line of treatment (cl. 1.54)", "invalid", 9200, "cl. 1.54",
         "Continued stay was on the treating doctor's advice; the insurer did not seek clarification.",
         "reasonable_customary"),
       D(2, 4000, "Consultation fees for last 4 days (cl. 1.54)", "invalid", 4000, "cl. 1.54",
         "Same: deduction was arbitrary.", "reasonable_customary"),
       D(3, 2807, "Other deductions", "valid", 0, "", "Not set aside.", "other", cite=False)],
      45478, 29471, total=13200),

    A("AW20", "individual_mediclaim_2015_16#0252", OIC, "Happy Family Floater Policy", 75000, None,
      "Cardiac procedure with IABP insertion", ("room", 0, 0), "unknown",
      ["[Co-payment] 10% co-payment on admissible claims.",
       "[Sum insured] Claim payable up to the sum insured applicable at the time of the claim (Rs 75,000)."],
      [("other", "Hospital bill", 149392, None)],
      [D(1, 11801, "10% co-payment", "valid", 0, "Co-payment", "As per policy.", "copay", cite=False),
       D(1, 10000, "IABP insertion charges not payable", "valid", 0, "", "Upheld.", "non_payable", cite=False),
       D(1, 31214, "Above applicable sum insured Rs 75,000", "valid", 0, "Sum insured", "Upheld.", "sublimit",
         cite=False),
       D(1, 19300, "Amount counted twice in the bill", "valid", 0, "", "Upheld.", "arithmetic", cite=False),
       D(1, 2077, "Non-medical items not payable", "valid", 0, "", "Upheld.", "non_payable", cite=False)],
      149392, 75000, total=0),

    A("AW21", "individual_mediclaim_2015_16#0255", NIA, "Mediclaim Policy 2007", None, 4, "Mouth cancer",
      ("room above 1% of SI", 0, 0), "unknown",
      [ROOM1, "[cl. 2.3/2.4] Surgeon, consultant fees; anaesthesia, OT, medicines, diagnostics etc. (no "
              "proportionate-deduction condition in this wording)."],
      [("room", "Room charges", NA, 4), ("pharmacy", "Pharmacy / non-medical items", NA, None),
       ("other", "Other charges", NA, None)],
      [D(1, 3200, "Room charges above 1% of SI", "valid", 0, "cl. 2.1", "Room rent above the limit is not payable.",
         "room_cap"),
       D(2, 655, "Pharmacy charges / non-medical items", "valid", 0, "", "Not set aside.", "non_payable",
         cite=False),
       D(3, 42705, "Other charges deducted proportionately (higher room category)", "invalid", 42705, "cl. 2.3/2.4",
         "The 2007 wording has no proportionate-deduction condition for 2.3 & 2.4; the deduction is arbitrary.",
         "proportionate")],
      115529, 68969, total=42705, total_exact=False,
      note="Award orders Rs 57,295, which also covers a Rs 11,400 bill omitted from the claim form."),

    A("AW22", "individual_mediclaim_2015_16#0261", "Insurer (named in award)", "Mediclaim Policy", 275000, None,
      "Cataract surgery", ("day care", 0, 0), "unknown",
      ["[cl. 1.2.1(a)] Cataract surgery: actual expenses or 25% of sum insured, whichever is less.",
       "[cl. 3.33] Reasonable & customary charges: " + RC],
      [("procedure", "Cataract surgery", 64582, None)],
      [D(1, 31500, "Above reasonable & customary charges (cl. 3.33)", "invalid", 31500, "cl. 1.2.1(a)",
         "Expenses of Rs 64,582 are within the cataract limit of 25% of SI (Rs 68,750).", "reasonable_customary")],
      64582, 33082, total=31500),

    A("AW23", "individual_mediclaim_2015_16#0265", NIC, "Mediclaim Policy", None, None, "Surgery",
      ("room", 0, 0), "unknown", ["[cl. 3.29] Reasonable, customary & necessary expenses: " + RC],
      [("surgeon", "Surgeon charges", NA, None), ("ot", "OT charges", NA, None), ("other", "Other charges", NA, None)],
      [D(1, 7500, "Surgeon & OT charges above reasonable charges (cl. 3.29)", "invalid", 7500, "cl. 3.29",
         "No comparative rate charts from similar hospitals nearby; deduction on assumption is arbitrary.",
         "reasonable_customary"),
       D(3, 508, "Other deductions", "valid", 0, "", "Not set aside.", "other", cite=False)],
      51548, 43540, total=7500),

    A("AW24", "individual_mediclaim_2015_16#0268", NIC, "Mediclaim Policy", None, 1, "Surgery",
      ("room", 0, 0), "unknown", ["[cl. 3.26] Reasonable charges: " + RC],
      [("surgeon", "Surgeon charges", NA, None), ("ot", "OT charges", NA, None), ("other", "Other charges", NA, None)],
      [D(1, 8500, "Surgeon charges above reasonable charges (cl. 3.26)", "invalid", 8500, "cl. 3.26",
         "No comparative rate charts; deduction on assumption is arbitrary.", "reasonable_customary"),
       D(2, 3000, "OT charges above reasonable charges (cl. 3.26)", "invalid", 3000, "cl. 3.26",
         "No comparative rate charts; deduction on assumption is arbitrary.", "reasonable_customary")],
      53463, 41963, total=11500),

    A("AW25", "individual_mediclaim_2015_16#0279", NIA, "Mediclaim Policy 2007", 100000, 2,
      "Hypertension, diabetes, acute severe gastritis", ("room incl. nursing", 2600, 0), "unknown",
      [ROOM1 + " Insured entitled to Rs 1,000/day including nursing.",
       "[cl. 2.3/2.4] Surgeon, consultant fees; anaesthesia, OT, medicines, diagnostics etc. (no "
       "proportionate-deduction condition in this wording)."],
      [("room", "Room incl. nursing", NA, 2), ("diagnostics", "Laboratory charges", NA, None),
       ("diagnostics", "Sonography charges", NA, None), ("doctor", "Doctor's visit charges", NA, None),
       ("non_medical", "Glucometer charges", 400, None), ("other", "Other charges", NA, None)],
      [D(1, 1600, "Room rent above entitled Rs 1,000/day", "valid", 0, "cl. 2.1", "Room rent above the limit.",
         "room_cap"),
       D(2, 540, "Laboratory charges reduced proportionately", "invalid", 540, "cl. 2.3/2.4",
         "No proportionate-deduction condition in the 2007 wording.", "prop_on_diagnostics"),
       D(3, 327, "Sonography charges reduced proportionately", "invalid", 327, "cl. 2.3/2.4",
         "No proportionate-deduction condition in the 2007 wording.", "prop_on_diagnostics"),
       D(4, 1308, "Doctor's visit charges reduced proportionately", "invalid", 1308, "cl. 2.3/2.4",
         "No proportionate-deduction condition in the 2007 wording.", "proportionate"),
       D(5, 400, "Non-medical (glucometer)", "valid", 0, "", "Non-medical items are not payable.", "non_payable",
         cite=False),
       D(6, 825, "Other (not itemised in the award)", "valid", 0, "", "Not set aside.", "other", cite=False)],
      11136, 6136, total=2175),

    A("AW26", "individual_mediclaim_2015_16#0281", NIC, "Silver Plan Happy Family Floater Policy", None, None,
      "Thyroglossal cyst surgery (two separate surgeries, 5-6 hours)", ("semi-special room", 0, 0), "unknown",
      ["[Reasonable charges] " + RC, "[Co-payment] Co-payment as per policy terms.",
       "[Non-payable] Service charges and miscellaneous charges are not payable."],
      [("surgeon", "Surgeon's charges", NA, None), ("ot", "OT charges", NA, None),
       ("other", "Service charges", 20223, None), ("other", "Miscellaneous charges", 618, None),
       ("other", "Other charges", NA, None)],
      [D(1, 20000, "Surgeon's charges above reasonable charges (average tariff)", "invalid", 20000,
         "Reasonable charges", "Hospital certificate justifies the charges for two separate surgeries.",
         "reasonable_customary", cite=False),
       D(2, 6000, "OT charges above reasonable charges", "invalid", 6000, "Reasonable charges",
         "Same as above.", "reasonable_customary", cite=False),
       D(3, 20223, "Service charges not payable", "valid", 0, "Non-payable", "As per policy.", "non_payable",
         cite=False),
       D(None, 14189, "Co-payment", "valid", 0, "Co-payment", "As per policy.", "copay", cite=False),
       D(4, 618, "Miscellaneous charges", "valid", 0, "Non-payable", "As per policy.", "non_payable", cite=False),
       D(5, 299, "Other (not itemised in the award)", "valid", 0, "", "Not set aside.", "other", cite=False)],
      189031, 127702, total=26000),

    A("AW27", "individual_mediclaim_2015_16#0282", NIC, "Mediclaim Policy", None, None, "Surgery",
      ("room", 0, 0), "unknown", ["[cl. 3.29] Reasonable charges: " + RC],
      [("surgeon", "Surgeon's charges", NA, None), ("ot", "OT charges", NA, None),
       ("other", "Miscellaneous charges", 751, None), ("other", "Other charges", NA, None)],
      [D(1, 25000, "Surgeon's charges above reasonable & customary (cl. 3.29)", "invalid", 25000, "cl. 3.29",
         "No comparative rate charts or basis given.", "reasonable_customary"),
       D(2, 9000, "OT charges above reasonable & customary (cl. 3.29)", "invalid", 9000, "cl. 3.29",
         "No comparative rate charts or basis given.", "reasonable_customary"),
       D(3, 751, "Miscellaneous charges not payable", "valid", 0, "", "Correct.", "non_payable", cite=False)],
      108267, 73516, total=34000),

    A("AW28", "individual_mediclaim_2015_16#0284", NIA, "Mediclaim Policy", 50000, 1,
      "Left eye retinal detachment (day care)", ("room", 1000, 0), "no",
      [ROOM1, NOTE_ENT],
      [("room", "Room charges", 1000, 1), ("surgeon", "Surgeon and other charges", NA, None),
       ("pharmacy", "Medicines", 1000, None), ("doctor", "Consultation", 558, None)],
      [D(1, 500, "Excess room rent above Rs 500/day", "valid", 0, "cl. 2.1", "Room rent above 1% of SI.",
         "room_cap"),
       D(2, 21725, "Deducted proportionately as per entitled room category", "invalid", 21725, "cl. 2.3/2.4 Note",
         "Hospital gave no tariff and the surgeon charges the same fee for every room category, so the "
         "proportionate deduction is arbitrary.", "prop_no_differential_billing"),
       D(3, 1000, "Medicine supply without drug licence / TIN number", "invalid", 1000, "",
         "Set aside by the Ombudsman.", "other", cite=False),
       D(4, 558, "Consulting letter not attached", "invalid", 558, "", "Set aside by the Ombudsman.", "other",
         cite=False)],
      44630, 20847, total=23283,
      facts=["Treating surgeon confirmed the same surgeon fee for all room categories; hospital provided no tariff."]),

    A("AW29", "individual_mediclaim_2015_16#0289", "Max Bupa Health Insurance Co. Ltd.", "Health policy", None, 1,
      "Cataract surgery", ("day care", 0, 0), "unknown",
      ["[cl. 2.7] Limit on cataract: liability limited to actual or maximum Rs 24,000 (inclusive of all charges, "
       "excluding service tax) for each eye, whichever is less."],
      [("procedure", "Cataract surgery (one eye)", 65000, None)],
      [D(1, 41000, "Cataract limit Rs 24,000 per eye (cl. 2.7)", "valid", 0, "cl. 2.7",
         "The cataract limit applies; maximum Rs 24,000 was paid.", "sublimit")],
      65000, 24000, total=0),

    A("AW30", "individual_mediclaim_2015_16#0293", NIC, "Family Medicare Policy 2014", 100000, None,
      "Hernia surgery", ("room", 0, 0), "unknown",
      ["[cl. 1.2F] Expenses for hernia surgeries restricted to 15% of sum insured subject to maximum Rs 1,00,000."],
      [("procedure", "Hernia surgery", 143916, None)],
      [D(1, 128916, "Hernia limit 15% of SI (cl. 1.2F)", "valid", 0, "cl. 1.2F",
         "15% of the Rs 1,00,000 sum insured is Rs 15,000, which was paid.", "sublimit")],
      143916, 15000, total=0),

    A("AW31", "individual_mediclaim_2015_16#0294", NIA, "Mediclaim Policy", None, None,
      "Hospitalisation (insurer says manageable on OPD)", ("room", 0, 0), "unknown",
      ["[Post-hospitalisation] Relevant follow-up expenses after discharge are payable as post-hospitalisation.",
       "[Admissibility] Investigations must be advised by the treating doctor."],
      [("diagnostics", "2D echo", 3000, None), ("diagnostics", "TSH test", 700, None),
       ("other", "Miscellaneous charges", 286, None), ("doctor", "Follow-up charges", 170, None)],
      [D(1, 3000, "2D echo not advised / not related", "valid", 0, "Admissibility",
         "No advice for 2D echo by the treating doctor.", "other", cite=False),
       D(2, 700, "Deduction (unexplained)", "invalid", 700, "Admissibility",
         "The doctor specifically advised the TSH test.", "other", cite=False),
       D(3, 286, "Miscellaneous charges", "invalid", 286, "", "Deduction not explained in the settlement letter.",
         "other", cite=False),
       D(4, 170, "Follow-up charges", "invalid", 170, "Post-hospitalisation",
         "Could be considered as post-hospitalisation expenses.", "other", cite=False)],
      16647, 12491, total=1156),

    A("AW32", "individual_mediclaim_2015_16#0295", UIIC, "Mediclaim Policy", None, 3,
      "3rd degree prolapse with cystocele and rectocele", ("room above 1% of SI", 0, 0), "unknown",
      ["[cl. 2.1] Room, boarding & nursing expenses not exceeding 1.0% of sum insured (without cumulative bonus) "
       "per day or actual, whichever is less; ICU/ICCU not exceeding 2% of sum insured per day. " + PROP_ALL],
      [("room", "Room rent", NA, 3), ("nursing", "Nursing charges", NA, 3), ("other", "Other charges", NA, None),
       ("non_medical", "Registration charge", 100, None), ("non_medical", "Non-medical items", 130, None),
       ("other", "Bills (receipts)", 2540, None)],
      [D(1, 600, "Room rent above 1% of SI", "valid", 0, "cl. 2.1", "As per the room-rent limit.", "room_cap"),
       D(2, 1800, "Nursing charges above limit", "valid", 0, "cl. 2.1", "As per the room-rent limit.", "room_cap"),
       D(3, 15420, "Other charges deducted proportionately (cl. 2.1 note)", "invalid", 15420, "cl. 2.1",
         "The insurer failed to show that the hospital charged other expenses according to room rent; without "
         "that evidence the proportionate deduction is not payable.", "prop_no_differential_billing"),
       D(4, 100, "Registration charge not payable", "valid", 0, "", "Not payable.", "non_payable", cite=False),
       D(5, 130, "Non-medical items not payable", "valid", 0, "", "Not payable.", "non_payable", cite=False),
       D(6, 2540, "Bill receipts not accepted", "invalid", 2540, "",
         "The insured submitted authentic bill receipts.", "other", cite=False),
       D(3, 225, "Other (not itemised in the award)", "valid", 0, "", "Not set aside.", "other", cite=False)],
      55374, 34559, total=17960),

    A("AW33", "individual_mediclaim_2015_16#0296", OIC, "Mediclaim Policy", None, 2, "L3-L4 disc prolapse",
      ("room above entitled category", 0, 0), "yes",
      ["[cl. 1.2 C & D] If a room above the entitled category is taken, all other charges are reduced in "
       "proportion.",
       "[Non-payable] Hospital service charge, registration charge and listed consumables are not payable."],
      [("other", "Hospital bill", 176534, None)],
      [D(1, 79968, "Proportionate deduction of other charges (cl. 1.2 C & D); service, registration charges and "
                   "consumables not payable", "valid", 0, "cl. 1.2 C & D",
         "Hospital tariff confirms surgeon, consultant and diagnostic charges vary by room category, so the "
         "proportionate deduction is in order.", "proportionate")],
      176534, 96566, total=0,
      facts=["Hospital tariff confirms all other charges are billed according to room category."]),

    A("AW34", "individual_mediclaim_2015_16#0299", OIC, "Mediclaim Policy", None, 1, "Surgery",
      ("room", 0, 0), "unknown", ["[cl. 3.29] Reasonable & customary charges: " + RC],
      [("procedure", "Surgery", 60900, None)],
      [D(1, 42900, "Above reasonable & customary charges (cl. 3.29)", "invalid", 42900, "cl. 3.29",
         "No basis shown for the reduction.", "reasonable_customary")],
      60900, 18000, total=42900,
      note="The award covers two identical claims (Rs 85,800 in all); one claim is encoded."),

    A("AW35", "individual_mediclaim_2015_16#0301", NIC, "Mediclaim Policy", 100000, None,
      "Suspected swine flu (test negative); admitted to special isolation room", ("special isolation room", 0, 0),
      "unknown",
      ["[cl. 2.1] Room rent, boarding & nursing as provided by the hospital not exceeding 1% of sum insured "
       "(excluding cumulative bonus) per day/actual whichever is less.",
       "[cl. 2.3/2.4 Note 1] Amounts payable under 2.3 and 2.4 at the rate applicable to the entitled category."],
      [("room", "Special isolation room", NA, None), ("other", "Other charges", NA, None)],
      [D(1, 11183, "Room rent above Rs 1,000/day and other charges as per entitled category", "valid", 0,
         "cl. 2.1", "Swine flu was only suspected and the test was negative, so the higher room was the insured's "
         "choice; deductions are per policy.", "proportionate")],
      17819, 6636, total=0),
]

GENERIC_HOSPITAL = "Hospital (name withheld)"


def build(spec: dict) -> tuple[Case, dict]:
    lines = [BillLine(line_id=f"B{i}", category=c, description=d, amount=float(a or 0), days=n)
             for i, (c, d, a, n) in enumerate(spec["lines"], 1)]
    deds, gold = [], []
    for j, d in enumerate(spec["deds"], 1):
        lid = f"D{j}"
        cite = f"{spec['product']} ({spec['insurer']}) {d['cid']}".strip()
        deds.append(Deduction(line_id=lid, bill_line_id=f"B{d['bill']}" if d["bill"] else None, amount=d["amount"],
                              reason=d["reason"], reason_code=d["slice"]))
        gold.append(DeductionVerdict(line_id=lid, amount_deducted=d["amount"], verdict=d["verdict"],
                                     basis="policy" if d["cite"] else "none", citation=cite,
                                     recoverable_amount=d["rec"], explanation=d["expl"],
                                     correct_deduction=d["amount"] - d["rec"], error_type=f"award:{d['slice']}",
                                     rupee_exact=d["exact"], cite_scored=d["cite"]))
    tot_ded = round(sum(d["amount"] for d in spec["deds"]), 2)
    claimed = spec["claimed"] if spec["claimed"] is not None else 0.0
    paid = spec["paid"] if spec["paid"] is not None else (claimed - tot_ded if spec["claimed"] else 0.0)
    rt, rr, ir = spec["room"]
    case = Case(case_id=spec["id"], split="awards", policy_id=f"award:{spec['insurer']}", language="en",
                hospital_differential_billing=spec["db"],
                schedule=Schedule(sum_insured=spec["si"] or 0, policy_age_days=0),
                bill=Bill(hospital=GENERIC_HOSPITAL, admission_days=spec["days"] or 0, diagnosis=spec["diag"],
                          condition_key="award", room_type=rt, room_rate_per_day=rr, icu_rate_per_day=ir, lines=lines),
                settlement=Settlement(claimed=claimed, deductions=deds, paid=paid),
                gold=Audit(deductions=gold, copay_on_recovered=spec["copay"], total_recoverable=spec["total"],
                           total_exact=spec["total_exact"], confidence="medium"),
                error_types=sorted({d["slice"] for d in spec["deds"]}))
    return case, spec


def _rs(x):
    return "not itemised" if x is None else f"{x:,.0f}"


def render_award_input(case: Case, spec: dict) -> str:
    """Same section layout as prompts.render_input, but terms are the clauses quoted/paraphrased in the award."""
    b, st = case.bill, case.settlement
    terms = [f"Policy: {spec['product']} - {spec['insurer']}"] + spec["terms"]
    sched = [f"Sum insured: Rs {spec['si']:,.0f}" if spec["si"] else "Sum insured: not stated"]
    bill = [f"Claim reference: CS-{case.case_id}",
            f"Hospital: {b.hospital}; admitted {spec['days'] or 'n/a'} days; diagnosis: {b.diagnosis}",
            f"Room occupied: {b.room_type}" + (f" @ Rs {b.room_rate_per_day:,.0f}/day" if b.room_rate_per_day else "")
            + (f"; ICU @ Rs {b.icu_rate_per_day:,.0f}/day" if b.icu_rate_per_day else "")]
    bill += [f"Fact on record: {f}" for f in spec["facts"]]
    bill.append("line_id | category | description | amount (Rs) | days")
    bill += [f"{l.line_id} | {l.category.value} | {l.description} | {_rs(a)} | {l.days or ''}"
             for l, (_, _, a, _) in zip(b.lines, spec["lines"])]
    bill.append(f"Total billed: Rs {spec['claimed']:,.0f}" if spec["claimed"] else "Total billed: not stated")
    sett = ["line_id | bill line | amount deducted (Rs) | insurer's reason"]
    sett += [f"{d.line_id} | {d.bill_line_id or 'whole claim'} | {d.amount:,.0f} | {d.reason}" for d in st.deductions]
    sett.append(f"Amount paid: Rs {spec['paid']:,.0f}" if spec["paid"] else "Amount paid: not stated")
    return (f"POLICY TERMS\n" + "\n".join(terms) + "\n\nPOLICY SCHEDULE\n" + "\n".join(sched)
            + "\n\nHOSPITAL BILL\n" + "\n".join(bill) + "\n\nINSURER DEDUCTION SHEET\n" + "\n".join(sett)
            + f"\n\nHospital follows differential billing by room category: {case.hospital_differential_billing}"
            + "\nGrievance language: English\n\n" + OUTPUT_SPEC)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    built = [build(s) for s in CASES]
    with (OUT / "awards.jsonl").open("w") as fc, (OUT / "awards_sft.jsonl").open("w") as fs:
        for case, spec in built:
            fc.write(case.model_dump_json() + "\n")
            fs.write(json.dumps({"id": case.case_id, "policy_id": case.policy_id, "language": "en",
                                 "error_types": case.error_types, "system": SYSTEM,
                                 "prompt": render_award_input(case, spec), "source": spec["src"],
                                 "note": spec["note"]}, ensure_ascii=False) + "\n")
    # human review cards
    md = ["# Awards test set: review cards", "",
          "Human check: for each case confirm (1) no personal data, (2) deductions and amounts match the award, "
          "(3) gold verdicts match the Ombudsman's decision. Tick the box when checked.", ""]
    n_ded = 0
    from collections import Counter
    vc, sc = Counter(), Counter()
    for case, spec in built:
        md += [f"## {case.case_id} - {spec['insurer']}, {spec['product']}  (source: {spec['src']})", "",
               f"- [ ] reviewed", f"- Diagnosis: {case.bill.diagnosis}"]
        for g, d in zip(case.gold.deductions, spec["deds"]):
            n_ded += 1
            vc[g.verdict] += 1
            sc[d["slice"]] += 1
            md.append(f"- {g.line_id}: Rs {g.amount_deducted:,.0f} \"{d['reason']}\" -> **{g.verdict}**, recoverable "
                      f"Rs {g.recoverable_amount:,.0f}{'' if d['exact'] else ' (rupees not scored)'}")
        md.append(f"- Total recoverable (Ombudsman): Rs {case.gold.total_recoverable:,.0f}"
                  + ("" if spec["total_exact"] else " (not scored)"))
        if spec["note"]:
            md.append(f"- Note: {spec['note']}")
        md.append("")
    (OUT / "awards_cards.md").write_text("\n".join(md))
    stats = {"cases": len(built), "deductions": n_ded, "verdicts": dict(vc), "slices": dict(sc)}
    (OUT / "stats.json").write_text(json.dumps(stats, indent=2))
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
