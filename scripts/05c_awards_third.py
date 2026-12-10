"""Step 5c: a third real-world test set (fresh blind set) from Insurance Ombudsman awards not used in steps 5 or 5b.

Built 11 Dec 2026, after v2 was released, to give the real-award result more statistical power. Sources:
- a second pass over the 2012-16 GIC mediclaim books (raw/awards/candidates_pass2.jsonl: 81 segments with a wider
  partial-settlement filter, none of them among the 77 step-5 candidates);
- the April 2021 health-individual compilation (CIO), fetched from the Internet Archive on 11 Dec 2026
  (raw/awards/candidates_2021.jsonl: 17 partial-settlement candidates of 123 awards). These awards post-date the
  IRDAI 2020 proportionate-deduction circular.
Each award was drafted into the schema by a reader working only from the award text and checked case by case
(raw/awards/pass2/notes_batch*.md, kept local because they quote award text). Gold labels were frozen before any
model was run on these cases. Cases dropped before freezing, as too weak: AC105 and AC405 (final order missing
from the text), AC207 (whole-claim repudiation encoded as a line), AC506 (line total differs from the award total),
AC104, AC106 and AC305 (amount ordered not derivable from the award's input), AC401 (deduction split not given
in the award). An independent second reader checked every
case against its award; wording that restated the Ombudsman's findings in the model input was removed.

Same schema, pseudonymisation and gold mapping as step 5. No model choice is made on this set.

Run:  python scripts/05c_awards_third.py   -> data/awards_third/awards.jsonl, awards_sft.jsonl, awards_cards.md
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("awards5b", ROOT / "scripts" / "05b_awards_blind.py")
b = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b)
aw = b.aw
A, D, NA = aw.A, aw.D, aw.NA
NIA, NIC, OIC, UIIC = aw.NIA, aw.NIC, aw.OIC, aw.UIIC
STAR, AMH = b.STAR, b.AMH
RC, ROOM1, NOTE_ENT, PROP_ALL = aw.RC, aw.ROOM1, aw.NOTE_ENT, aw.PROP_ALL
CAT, NO_TERMS, NONE = b.CAT, b.NO_TERMS, b.NONE
DROPPED = {"AC105", "AC405", "AC207", "AC506", "AC104", "AC106", "AC305", "AC401"}  # AC104/AC106 dropped on independent check

# ---- batch 1
CASES_B1 = [
    A("AC101", "mediclaim_2015_apr_sep#0037", NIA, "Mediclaim Policy 2012", None, None,
      "Right eye combined cataract surgery and Descemet stripping endothelial keratoplasty (cornea surgery)", NONE,
      "unknown",
      ["[Reasonable & customary] " + RC],
      [("procedure", "Cataract surgery (part restricted to the cataract cap, not disputed)", NA, None),
       ("procedure", "Cornea surgery (DSEK) and related charges", NA, None)],
      [D(2, 53350, "Cornea surgery charges above reasonable & customary", "invalid", 53350, "",
         "The insurer gave no rate charts of other hospitals in the area and no specific grounds, so the reasonable & "
         "customary cut on the cornea surgery (which has no upper limit in the policy) is unsupported.",
         "reasonable_customary", cite=False)],
      143685, 66285, total=53350,
      facts=["The insurer applied a ceiling to the cataract part (Rs 24,000 paid for it), which is not disputed.",
             "The insurer produced no rate charts of other hospitals in the geographical area.",
             "The complainant says the policy sets no upper limit for cornea surgery.",
             "The PPN hospital list and declined-hospital list were not given to the insured with the policy."],
      note="Claimed minus paid is Rs 77,400; the other Rs 24,050 (cataract cap) was not disputed and is left out. "
           "The insurer's RTI deduction sheet shows a different paid figure (Rs 74,900) from what was received "
           "(Rs 66,285); the award orders the Rs 53,350 balance. Segment tail carries the header of the next award, "
           "ignored."),

    A("AC102", "mediclaim_2015_apr_sep#0178", UIIC, "Mediclaim Policy", 300000, None,
      "Knee replacement surgery (degenerative condition)", NONE, "unknown",
      ["[Major surgery] Per the complainant: the policy pays up to 70% of the available sum insured for a major "
       "surgery (clause text not quoted in the award).",
       "[Enhanced sum insured] Per the insurer: for a degenerative/progressive condition the benefit of an "
       "enhanced sum insured is not available unless the insured has 48 months of continuous insurance "
       "(clause text not quoted in the award)."],
      [("procedure", "Knee replacement surgery (hospital bill)", 265000, None)],
      [D(1, 125000, "Enhanced sum insured not available for a degenerative condition without 48 months of "
                    "continuous insurance", "valid", 0, "",
         "Knee replacement treats a degenerative problem that develops over a long time, and the sum insured under "
         "the earlier policies was lower; settling on that basis is justified.", "waiting_period", cite=False)],
      265000, 140000, total=0,
      facts=["The current sum insured is Rs 3,00,000; the sum insured under earlier policies was lower.",
             "The insurer says the insured did not have 48 months of continuous insurance at the enhanced sum insured."],
      note="Policy name not given in the award; both terms are paraphrases of the parties' statements "
           "(confidence: uncertain). The earlier sum insured is not stated, so Rs 1,40,000 cannot be recomputed."),

    A("AC103", "mediclaim_2015_apr_sep#0283", "Religare Health Insurance Co. Ltd.", "Health Insurance Policy", None,
      None, "Surgery with biopsy (diagnosis not stated)", NONE, "unknown", [NO_TERMS],
      [("non_medical", "Admission charges", 1000, None), ("non_medical", "Documentation charges", 250, None),
       ("consumables", "Harmonic scalpel", 5500, None), ("non_medical", "Food and beverages", 118, None),
       ("other", "Other hospital charges", NA, None)],
      [D(3, 5500, "Harmonic scalpel is part of OT charges under IRDA regulations and is not paid separately",
         "invalid", 5500, "",
         "The hospital bill lists the harmonic scalpel separately, so it was not included in the OT charges and "
         "must be paid.", "non_payable", cite=False)],
      11259, 4391, total=5500,
      facts=["The hospital bill lists the harmonic scalpel charges under the hospital's 'non-payable items' heading."],
      note="Deductions of Rs 1,000 (admission), Rs 250 (documentation) and Rs 118 (food) were not disputed and are "
           "not ruled on; left out. Award orders the claim settled 'as admissible' on the finding that the scalpel "
           "should be paid."),

    A("AC104", "mediclaim_book17#0462", NIA, "Mediclaim Policy", None, None, "High fever (admitted on advice)", NONE,
      "unknown", [NO_TERMS],
      [("other", "Hospitalisation bill (Rs 20,000 paid cashless; balance paid by the insured)", 56373, None)],
      [D(1, 36373, "Balance not paid: original documents not submitted", "partially_valid", 35829, "",
         "The insured paid the balance to the hospital and the insurer was not justified in not settling it; "
         "Rs 35,829 more is payable.", "other", cite=False)],
      56373, 20000, total=35829,
      facts=["The insurer allowed only Rs 20,000 cashless; the insured paid the remaining Rs 36,373 to the hospital.",
             "The insurer said it would reconsider the claim on receipt of original documents."],
      note="The award does not explain the Rs 544 difference between the balance and the amount ordered."),

    A("AC105", "mediclaim_book17#0554", NIA, "Mediclaim Policy (2007)", 175000, 1, "Carcinoma breast", NONE,
      "unknown",
      ["[cl. 6(d)] If the average claim amount settled during the two previous policies exceeds 90% of the average "
       "sum insured, the Company may load the premium and deduct co-payment of 25% of the admissible claim "
       "(discretionary; paraphrased in the award)."],
      [("other", "Hospitalisation bill", 166836, 1)],
      [D(1, 37754, "25% co-payment under cl. 6(d) (adverse claim ratio in the two previous policies)", "invalid",
         37754, "cl. 6(d)",
         "Clause 6(d) is discretionary; the renewal schedule mentioned neither loading nor co-payment and the premium "
         "was unchanged, so the insurer waived it for that year and cannot apply it at claim stage.", "copay")],
      166836, 113262, total=37754,
      facts=["The policy schedule for the year of the claim mentions no co-payment or premium loading; the premium is "
             "the same as the previous year.",
             "The following year's schedule shows claim-experience loading and a co-payment.",
             "The insurer says the co-payment condition was on an additional sheet attached to the policy terms."],
      note="Total deducted Rs 53,574 under various heads; only the Rs 37,754 co-payment was disputed, the rest is "
           "left out. The segment is cut off after the findings: the finding that the co-payment deduction is not "
           "justified is explicit, but the operative order is not in the text (confidence: uncertain)."),

    A("AC106", "mediclaim_book18#0424", STAR, "Health Insurance Policy", None, None, "Surgery (diagnosis not stated)",
      NONE, "unknown", [NO_TERMS], [("other", "Hospitalisation bill", 89895, None)],
      [D(None, 23995, "Deductions as per policy terms (various heads; no reasons given to the insured)",
         "partially_valid", 10745, "",
         "Accurate reasons were not given for the deductions on items 8 to 10 of the assessment sheet; Rs 10,745 "
         "more is payable.", "other", exact=False, cite=False)],
      89895, 65900, total=10745, total_exact=False,
      facts=["The insurer did not give the insured reasons for its deductions.",
             "The insurer's claim process sheet does not give accurate reasons for the deductions on items 8 to 10."],
      note="The award does not itemise the deductions; rupees for the split are not scored."),

    A("AC107", "mediclaim_book18#0482", NIC, "Mediclaim Policy", None, 3, "Right eye cataract surgery", NONE,
      "unknown", [NO_TERMS],
      [("procedure", "Cataract package balance paid by the insured; "
                     "Rs 10,800 of the Rs 14,000 package was paid cashless", 4446, None)],
      [D(1, 3540, "Balance of reimbursement claim disallowed (reasons not stated in the award)", "partially_valid",
         3200, "",
         "The hospital stay and professional charges paid by the insured (Rs 3,200) are payable.", "other",
         cite=False)],
      4446, 906, total=3200,
      note="Reimbursement claim only (cashless part settled separately). Rs 3,200 equals the package of Rs 14,000 "
           "less the Rs 10,800 paid cashless."),

    A("AC108", "individual_mediclaim_gen#0035", NIA, "Mediclaim Policy", None, None,
      "Carcinoma ovary: follow-up tests and treatment without hospitalisation", NONE, "unknown",
      ["[cl. C] Expenses relating to diagnostic tests without hospitalisation (as cited by the insurer; clause "
       "wording not quoted in the award).",
       "[Pre/post-hospitalisation] Expenses are payable only within the pre- and post-hospitalisation period "
       "(as cited by the insurer)."],
      [("diagnostics", "Sonography charges", 2800, None),
       ("diagnostics", "Pathology tests and other medical bills (no hospitalisation)", 16124, None)],
      [D(2, 16124, "No hospitalisation; beyond the pre- and post-hospitalisation period", "valid", 0, "",
         "There was no hospitalisation; only the sonography charges were payable under clause C, and these were "
         "already paid.", "pre_post_hospitalisation", cite=False)],
      18924, 2800, total=0,
      facts=["The bills relate to regular tests and follow-up during cancer treatment with no hospitalisation in "
             "the claim."]),

    A("AC109", "individual_mediclaim_gen#0207", UIIC, "Individual Health Insurance Policy", None, None,
      "Right eye cataract surgery (phacoemulsification) with multifocal IOL", NONE, "unknown",
      ["[cl. 3.33] Reasonable & customary (standard IRDAI definition; clause wording not quoted in the award): " + RC],
      [("procedure", "Cataract surgery with multifocal lens (hospital bill)", 55794, None)],
      [D(1, 25000, "Not reasonable & customary (cl. 3.33)", "invalid", 25000, "cl. 3.33",
         "The insurer produced no rate charts of hospitals in the area and the policy does not bar a multifocal "
         "lens, which the surgeon advised; the cut is unsupported.", "reasonable_customary")],
      55794, 30794, total=25000,
      facts=["The insurer produced no rate charts of other hospitals in the geographical area.",
             "The operating surgeon advised a multifocal lens.",
             "The insurer had earlier paid the claim for the other eye with a multifocal lens."]),

    A("AC110", "individual_mediclaim_gen#0225", UIIC, "Individual Health Policy", None, 3, "Appendectomy", NONE,
      "unknown",
      ["[cl. 3.33] Reasonable & customary (standard IRDAI definition; clause wording not quoted in the award): " + RC],
      [("other", "Hospitalisation bill (appendectomy)", 87296, 3)],
      [D(1, 15900, "Reasonable & customary charges, based on a local surgeons' association rate list (cl. 3.34 "
                   "quoted)", "partially_valid", 14000, "cl. 3.33",
         "The surgeons' association rates are an arrangement between insurer and TPA, not part of the policy terms, "
         "and the insurer did not establish prevailing charges in the area; Rs 14,000 is payable.",
         "reasonable_customary", exact=False)],
      87296, 71396, total=14000, total_exact=False,
      facts=["The policy terms given to the insured do not say claims are paid per a surgeons' association rate list."],
      note="Award admits the complaint for Rs 14,000 without explaining the remaining Rs 1,900."),

    A("AC111", "individual_mediclaim_gen#0237", NIA, "Floater Mediclaim Policy 2007", 300000, 1,
      "Bilateral RIRS with laser lithotripsy, DJ stenting, RGP, cystoscopy, hysteroscopy and IUCD removal", NONE,
      "unknown",
      ["[cl. 3.35] Reasonable & customary (standard IRDAI definition; clause wording not quoted in the award): " + RC],
      [("non_medical", "Non-consumable / non-payable items", 715, None),
       ("other", "Procedure and other hospital charges", NA, None)],
      [D(1, 715, "Non-consumable items", "valid", 0, "", "The deduction for non-consumable items is in order.",
         "non_payable", cite=False),
       D(2, 52250, "Not reasonable & customary (cl. 3.35)", "invalid", 52250, "cl. 3.35",
         "The insurer gave no standard charges for the provider or prevailing charges in the area and no specific "
         "grounds, so the cut is not tenable.", "reasonable_customary")],
      180439, 127474, total=52250,
      facts=["The insurer produced no rate charts and did not point out specific grounds for the deduction."]),

    A("AC112", "individual_mediclaim_gen#0288", NIA, "Mediclaim Policy", 300000, 1,
      "Coronary artery disease, post-PCI status (patent stent)", NONE, "unknown",
      ["[cl. 5.17] An enhancement of sum insured is treated as fresh cover, and exclusions under cl. 4.1, 4.2 and "
       "4.3 apply to the incremental portion of the sum insured."],
      [("other", "Hospitalisation bill", 251028, 1)],
      [D(1, 151078, "Claim limited to the original sum insured of Rs 1,00,000 plus cumulative bonus Rs 30,000; "
                    "enhanced sum insured excluded (cl. 5.17)", "valid", 0, "cl. 5.17",
         "The heart disease existed before both enhancements, so the incremental sum insured is excluded and the "
         "claim is correctly settled on the original sum insured plus bonus.", "waiting_period")],
      251028, 99950, total=0,
      facts=["The sum insured was Rs 1,00,000 for many years, raised to Rs 2,00,000 in the previous policy year and "
             "to Rs 3,00,000 in the current policy year; cumulative bonus Rs 30,000.",
             "The insured has had hypertension, diabetes and heart disease since years before both enhancements."]),
]

# ---- batch 2
CASES_B2 = [
    A("AC201", "mediclaim_2015_apr_sep#0008", "Insurer (not named in award)", "Mediclaim Policy", None, 4,
      "Diverticular disease of colon with diverticular bleeding (shifted to a second hospital for lack of equipment)",
      NONE, "unknown",
      ["[cl. 4.4.21 / 4.4.22] Service charges and non-medical items are not payable; admission charges are "
       "payable (clause text not quoted)."],
      [("non_medical", "Admission charges", 3350, None),
       ("non_medical", "Service charges, non-medical items and other items deducted (two hospitals)", 13468, None),
       ("other", "Other hospitalisation charges (paid)", 9350, None)],
      [D(1, 3350, "Not payable (cl. 4.4.21, 4.4.22)", "invalid", 3350, "cl. 4.4.22",
         "Admission charges are payable under policy condition 4.4.22.", "non_payable"),
       D(2, 13468, "Service charges and non-medical items not payable (cl. 4.4.21, 4.4.22)", "valid", 0,
         "cl. 4.4.21 / 4.4.22", "Service charges and non-medical items are not payable; the other deductions "
         "follow the policy terms.", "non_payable")],
      26168, 9350, total=3350,
      note="Claimed amount derived as paid Rs 9,350 + disallowed Rs 16,818. The award says admission charges are payable "
           "and orders the balance of Rs 3,350; that Rs 3,350 equals the admission charges is inferred, and the "
           "split of the other Rs 13,468 is not itemised (confidence: uncertain on the line mapping, not on the "
           "total)."),

    A("AC202", "mediclaim_2015_apr_sep#0032", OIC, "Mediclaim Policy", None, None,
      "Cataract surgery on both eyes on separate dates (ACRYSOF IQ lens)", NONE, "unknown",
      ["[cl. 3.25] PPN clause: claims at preferred provider network hospitals are settled at the package rates "
       "agreed between the insurer and the PPN hospitals (clause text not quoted in the award)."],
      [("procedure", "Cataract surgery, first eye (hospital bill)", 38341, None),
       ("procedure", "Cataract surgery, second eye (hospital bill)", 38085, None)],
      [D(1, 17157, "Restricted to PPN package rate (cl. 3.25)", "invalid", 17157, "cl. 3.25",
         "The insured was never told of the PPN hospitals or their package rates, so the PPN cut cannot be applied.",
         "reasonable_customary"),
       D(2, 16756, "Restricted to PPN package rate (cl. 3.25)", "invalid", 16756, "cl. 3.25",
         "The insured was never told of the PPN hospitals or their package rates, so the PPN cut cannot be applied.",
         "reasonable_customary")],
      76426, 42513, total=33913,
      facts=["The insurer admitted the insured was not informed about the PPN hospitals or the agreed package rates.",
             "The insured says only a two-page policy schedule was given; the terms and conditions were not provided."],
      note="Award text names one insurer as issuer and another as respondent; the respondent is used. Per-eye "
           "deductions derived from the award's per-eye claimed and settled amounts (sum = Rs 33,913)."),

    A("AC203", "mediclaim_2015_apr_sep#0131", UIIC, "Group Mediclaim Policy (tailor-made employer group)", 156000,
      None, "Cervical canal stenosis; decompressive C3-7 laminectomy and L4-5 micro-discectomy", NONE, "unknown",
      ["[Co-payment] For parents, a co-payment of 25% on the total sum insured applies; the maximum payable is the "
       "sum insured less the co-payment (Rs 1,17,000 on a sum insured of Rs 1,56,000).",
       "[Group policy] Tailor-made group policy issued to an employer."],
      [("other", "Hospitalisation bill for spinal surgery (before hospital discount)", 204885, None)],
      [D(1, 87885, "Restricted to maximum limit of Rs 1,17,000 after 25% co-payment on the sum insured", "valid", 0,
         "", "The tailor-made group policy caps the payable amount at the sum insured less the 25% co-payment.",
         "copay", cite=False),
       D(1, 9352, "Hospital discount adjusted against the maximum limit", "valid", 0, "",
         "The discount given by the hospital was not paid by the insured, so it is rightly adjusted.", "other",
         cite=False)],
      204885, 107648, total=0,
      facts=["The hospital allowed a discount of Rs 9,352 on the bill."],
      note="Ombudsman dismissed the complaint: settlement held as per the group policy terms."),

    A("AC204", "mediclaim_2015_apr_sep#0163", "Insurer (not named in award)", "Mediclaim Policy", None, None,
      "Congenital malformation of spinal cord (minor); de-tethering of cord surgery", NONE, "unknown",
      ["[Policy] A surgical appliance is a separate item, not included in OT charges (clause text not quoted)."],
      [("other", "Specialised micro-neurosurgical instrument brought by the surgeon (billed by the hospital)", 40000,
        None),
       ("other", "Other hospitalisation charges", 120496, None)],
      [D(1, 40000, "Instrument charges deducted (insurer's reason not stated in the award)", "invalid", 40000, "",
         "The instrument was used for the surgery and is a separate surgical appliance, not part of OT charges; "
         "the deduction is not justified.", "non_payable", cite=False)],
      160496, None, total=40000,
      facts=["The surgeon certified that the Rs 40,000 in the bill was for the specialised micro-neurosurgical "
             "instrument he brought for the surgery."],
      note="Insurer deducted Rs 66,113 under various heads; only the Rs 40,000 instrument deduction is ruled on "
           "(complaint allowed in part); the other Rs 26,113 is not itemised and is left out. Paid not stated "
           "(claimed less deductions would be Rs 94,383)."),

    A("AC205", "mediclaim_2015_apr_sep#0189", NIA, "Group Mediclaim Policy (employer group)", None, 8,
      "Blunt injury of right upper arm after a fall", NONE, "unknown",
      [NO_TERMS,
       "[Pre-hospitalisation] As applied by the insurer: pre-hospitalisation expenses are payable only when related "
       "to the cause of the hospitalisation (clause text not quoted)."],
      [("other", "Hospitalisation for the fall injury", 68420, 8),
       ("other", "Pre-hospitalisation bills (portal hypertension with chronic liver disease)", 12550, None)],
      [D(2, 12550, "Pre-hospitalisation expenses not related to the cause of hospitalisation", "valid", 0, "",
         "The hospitalisation was for a fall injury; the pre-hospitalisation bills were for chronic liver disease, "
         "which is unrelated, so they are not payable.", "pre_post_hospitalisation", cite=False)],
      80970, 68420, total=0,
      facts=["An earlier claim for the chronic liver disease had already been settled."]),

    A("AC206", "individual_mediclaim_gen#0036", NIC, "Sampoorna Suraksha Bima Policy", None, None,
      "Cataract surgery", NONE, "unknown",
      ["[Sec. 4] The company will pay to the insured person the amount of such expenses as are reasonably and "
       "necessarily incurred in respect of the treatment taken in the hospital as an in-patient."],
      [("procedure", "Cataract surgery (hospital bill)", 30909, None)],
      [D(1, 6000, "Excess over GIPSA package rate; only reasonable and necessary expenses payable (Sec. 4)", "valid",
         0, "Sec. 4", "The claim was settled at the amount found reasonable and necessary by comparison with GIPSA "
         "packages, as the policy condition provides.", "reasonable_customary")],
      30909, 24909, total=0,
      facts=["The TPA compared the cataract charges with GIPSA package rates."]),

    A("AC207", "individual_mediclaim_gen#0303", OIC, "Mediclaim Policy", None, 2, "Right renal stone; laser surgery",
      NONE, "unknown",
      ["[Renewal condition] The break in cover was condoned on condition that diseases contracted during the gap "
       "period are excluded and the expiring sum insured is not enhanced.",
       "[Pre-hospitalisation] Pre-hospitalisation expenses beyond 30 days before admission are not payable "
       "(as applied in the award; clause text not quoted)."],
      [("other", "Pre-hospitalisation expenses beyond 30 days before admission", 2954, None),
       ("pharmacy", "Medicine charges", NA, None), ("non_medical", "Miscellaneous charges", NA, None),
       ("ot", "OT charges", NA, None), ("other", "Laser machine and fibre charges", 10000, None),
       ("other", "Rest of the hospitalisation bill", NA, None)],
      [D(6, 84475, "Claim repudiated: disease contracted during the gap between policy expiry and renewal",
         "invalid", 84475, "Renewal condition",
         "The premium was deducted by the bank before expiry and sent to the insurer; the break was not the "
         "insured's fault, so the claim is payable.", "waiting_period"),
       D(1, 2954, "Pre-hospitalisation expenses beyond 30 days", "valid", 0, "",
         "Pre-hospitalisation expenses beyond 30 days are not payable.", "pre_post_hospitalisation", cite=False),
       D(2, 6305, "Medicine charges not permissible as per IRDAI guidelines", "valid", 0, "",
         "Upheld by the Ombudsman.", "non_payable", cite=False),
       D(3, 200, "Miscellaneous charges", "valid", 0, "", "Upheld by the Ombudsman.", "non_payable", cite=False),
       D(4, 2800, "OT charges (insurer's reason not stated in the award)", "invalid", 2800, "",
         "The OT charge deduction was arbitrary.", "other", cite=False),
       D(5, 10000, "Laser machine and fibre charges treated as rental charges", "invalid", 10000, "",
         "The deduction was arbitrary; the charges are payable as per IRDAI guidelines.", "non_payable",
         cite=False)],
      106734, 0.0, total=97275,
      facts=["The bank was authorised to pay premiums; it deducted the renewal premium before expiry and sent a "
             "banker's cheque to the insurer the same day. The complainant was not responsible for the break.",
             "The claim was repudiated on the ground that the disease was contracted during the gap period."],
      note="Whole-claim repudiation with itemised deductions ruled on. The repudiated remainder (Rs 84,475) is "
           "derived as claimed Rs 1,06,734 less the five itemised deductions; Rs 1,06,734 - 2,954 - 6,305 - 200 = "
           "Rs 97,275, the amount ordered, so it reconciles. Encoding the repudiation as a deduction line is a "
           "modelling choice (confidence: uncertain on whether it fits the deduction-audit format)."),
]

# ---- batch 3
CASES_B3 = [
    A("AC301", "mediclaim_2015_apr_sep#0010", "Insurer (not named in award)", "Mediclaim Policy", None, None,
      "Acute gastritis", NONE, "unknown", [NO_TERMS],
      [("other", "Hospitalisation bill balance after cashless, incl. post-hospitalisation expenses", 34352, None)],
      [D(1, 33002, "Disallowed as per PPN agreement with the hospital", "invalid", 33002, "",
         "The PPN agreement is between the insurer and the hospital; the insurer took no action on the hospital's "
         "overcharging and cannot pass the cut on to the insured.", "other", cite=False)],
      34352, 1350, total=33002,
      facts=["Total hospital expense Rs 62,302, of which Rs 30,000 was paid cashless; the balance claim of "
             "Rs 34,352 includes post-hospitalisation expenses.",
             "The hospital is a PPN hospital; after the hearing it admitted overcharging in the final bill due to a "
             "system error."],
      note="Claimed/paid refer to the reimbursement claim only (cashless Rs 30,000 not in dispute). Total expense "
           "Rs 62,302 vs cashless + balance Rs 64,352 differ because the balance includes post-hospitalisation "
           "bills. Ombudsman's reasoning is about insurer conduct rather than a policy clause."),

    A("AC302", "mediclaim_2015_apr_sep#0203", UIIC, "Mediclaim Policy", 150000, None,
      "Knee replacement (claim bills also include intra-vitreal injections)", NONE, "unknown", [NO_TERMS],
      [("pharmacy", "Intra-vitreal injections", 9251, None),
       ("other", "Other claim bills", NA, None)],
      [D(1, 9251, "Intra-vitreal injections not payable in Mediclaim policy", "invalid", 9251, "",
         "No policy term says intra-vitreal injections are not payable; the deduction has no basis.",
         "non_payable", cite=False)],
      404230, 90749, total=9251,
      facts=["At the hearing the insurer accepted that the policy terms nowhere state that intra-vitreal injections "
             "are not payable."],
      note="Award describes the claim as for knee replacement yet the disputed item is intra-vitreal (eye) "
           "injections; paid Rs 90,749 + Rs 9,251 = Rs 1,00,000. Sum insured Rs 1,50,000 (2012-13). Diagnosis "
           "wording: confidence: uncertain."),

    A("AC303", "mediclaim_2015_apr_sep#0312", "Insurer (not named in award)", "Individual Health Insurance Policy",
      450000, None, "Right eye cataract surgery with multifocal lens", NONE, "unknown", [NO_TERMS],
      [("procedure", "Cataract surgery with multifocal lens (hospital bill)", 70000, None)],
      [D(1, 51000, "Restricted to PPN package rate for cataract surgery with unifocal lens (Rs 19,000)", "invalid",
         51000, "", "Cashless was refused, so the stay counts as treatment in a non-network hospital and the PPN "
         "package does not apply; the policy does not restrict the insured to a unifocal lens.", "other",
         cite=False)],
      70000, 19000, total=51000,
      facts=["The hospital is a PPN network hospital; cashless was declined by the TPA for non-submission of an ID "
             "card that the insurer had never issued.",
             "The policy has no condition requiring the insured to opt only for a unifocal lens."]),

    A("AC304", "mediclaim_book17#0522", NIC, "Mediclaim Policy", 200000, None,
      "Osteoarthritis right knee; total knee replacement", NONE, "unknown",
      ["[PED] Pre-existing diseases are covered after 4 years of continuous cover (as stated by the insurer in "
       "the award; clause wording not quoted)."],
      [("other", "Total knee replacement hospitalisation", 181210, None)],
      [D(1, 117925, "Osteoarthritis under 4-year pre-existing disease waiting period; claim limited to the 2006-07 "
                    "sum insured of Rs 50,000 plus cumulative bonus", "invalid", 117925, "",
         "Knee pain began about a year before admission, and no policy condition limits the claim to the sum "
         "insured first opted; the current sum insured of Rs 2,00,000 applies.", "waiting_period", cite=False)],
      181210, 63285, total=117925,
      facts=["Discharge summary: progressively increasing right knee pain since 1 year.",
             "Sum insured Rs 2,00,000 in the current and the previous policy year; cover with this insurer since "
             "2006-07 (sum insured then Rs 50,000).",
             "No policy condition restricts the sum insured to the one initially opted."],
      note="Insurer said entitlement was Rs 57,375 (SI + CB) but paid Rs 63,285; the award orders the full balance "
           "Rs 1,17,925 (= claimed minus paid)."),

    A("AC305", "mediclaim_book18#0498", "Reliance General Insurance Co. Ltd.", "Mediclaim Policy", None, None,
      "Hospitalisation (diagnosis not stated)", NONE, "unknown", [NO_TERMS],
      [("other", "Hospitalisation bills", 10091, None)],
      [D(1, 6925, "Consultation papers not attached", "partially_valid", 6565, "",
         "The insured had submitted all requisite documents, so the deduction for missing papers is not justified; "
         "the Ombudsman ordered Rs 6,565 paid.", "other", exact=False, cite=False)],
      10091, 3166, total=6565, total_exact=False,
      facts=["The insured had submitted all requisite documents to the insurer."],
      note="Deduction = claimed minus paid (Rs 6,925); the award does not explain why Rs 360 of it was not ordered "
           "back, so the rupee figure is not derivable from the input."),

    A("AC306", "mediclaim_book18#0547", "Insurer (not named in award)", "Mediclaim Policy", None, None,
      "Cholelithiasis with recurrent cholecystitis; laparoscopic cholecystectomy (emergency)", NONE, "unknown",
      ["[Zone] Insured opted for Zone 3; treatment taken in Zone 2 attracts a 10% deduction on the claim (as "
       "stated by the insurer in the award; clause wording not quoted)."],
      [("other", "Hospitalisation bill balance after cashless (Rs 30,240 paid cashless)", 28843, None)],
      [D(1, 28843, "Not payable beyond PPN package tariff for cholecystectomy; 10% zone deduction", "partially_valid",
         25959, "", "The policy has no package tariff for cholecystectomy; the insurer-hospital package agreement "
         "does not bind the insured. Only the 10% zone deduction remains.", "other", cite=False)],
      28843, 0, total=25959,
      facts=["The policy conditions contain no package tariff for cholecystectomy; the complainant says she was unaware "
             "of any package scheme.",
             "The insured opted for Zone 3 and was treated in Zone 2."],
      note="Award orders Rs 25,959 = 90% of the Rs 28,843 balance; it does not discuss the zone deduction "
           "explicitly, so treating it as upheld is inferred from the arithmetic (confidence: uncertain)."),

    A("AC307", "individual_mediclaim_gen#0235", UIIC, "Individual Health Insurance Policy", None, None,
      "Right hemithyroidectomy", ("special room", 0, 0), "unknown",
      ["[cl. 3.33, 4.16, 4.21] Clauses cited by the insurer for the deductions (wording not quoted in the award)."],
      [("surgeon", "Surgeon / operation charges", 54000, None),
       ("pharmacy", "Medicines (with prescription)", 438, None),
       ("other", "Other hospital charges", NA, None)],
      [D(1, 12750, "Surgeon charges above the hospital's own schedule of charges", "valid", 0, "",
         "The hospital's schedule of charges quotes Rs 41,250 for surgeon charges in a special room; the cut of "
         "the excess stands.", "reasonable_customary", cite=False),
       D(2, 438, "Medicines Rs 438 disallowed (cl. 3.33/4.16/4.21 cited for the deductions)", "invalid", 438, "",
         "The medicines were supported by a prescription.", "non_payable", cite=False)],
      126883, 94184, total=438,
      facts=["The hospital's schedule of charges (valid on the date of treatment) quotes surgeon charges for a "
             "special room of Rs 41,250; the hospital charged Rs 54,000.",
             "The Rs 438 medicines purchase is supported by a prescription."],
      note="Total deducted Rs 32,699 under cl. 3.33, 4.16, 4.21; the remaining Rs 18,961 is not discussed in the "
           "award and is left out. Insurer's reason for the Rs 438 cut inferred from the finding; reason for the "
           "Rs 550 cut not stated (confidence: uncertain)."),

    A("AC308", "individual_mediclaim_gen#0235b", NIC, "BOI National Swasthya Bima Policy", 400000, None,
      "Left eye cataract surgery with PCIOL (phaco) under local anaesthesia", NONE, "unknown",
      ["[cl. 3.30] Reasonable and customary charges (clause cited by the insurer; standard IRDAI definition, "
       "wording not quoted in the award): " + RC],
      [("procedure", "Cataract surgery (hospital bill)", 34155, None)],
      [D(1, 10155, "Not reasonable and customary (cl. 3.30)", "invalid", 10155, "cl. 3.30",
         "The insurer cited the clause but did not establish or justify what the reasonable charge was.",
         "reasonable_customary")],
      34155, 24000, total=10155,
      facts=["The deduction sheet cites cl. 3.30 without stating a benchmark rate."],
      note="Second award in the segment; src suffixed 'b' as in step 5b."),

    A("AC309", "individual_mediclaim_gen#0274", UIIC, "Mediclaim Policy", None, None,
      "Idiopathic chondrolysis of right hip; surgery", NONE, "unknown", [NO_TERMS],
      [("surgeon", "Surgeon's fee (separate bill from the treating doctor)", NA, None),
       ("other", "Other hospitalisation charges", NA, None)],
      [D(1, 416975, "Surgeon's fee bill not part of the hospital bills", "invalid", 416975, "",
         "The surgeon treated the patient in the hospital during the stay; a separate bill does not make the fee "
         "inadmissible, and the insurer produced no evidence that the charges were unreasonable.",
         "reasonable_customary", exact=False, cite=False)],
      425000, 8025, total=416975, total_exact=False,
      facts=["Total expense Rs 5,48,272; the employer's group insurer paid Rs 1,23,272 and the balance Rs 4,25,000 "
             "was claimed under this policy.",
             "The insurer produced no comparative fee chart of similar hospitals in the area and did not check the "
             "doctor's charges elsewhere."],
      note="Award directs payment of Rs 4,25,000 (the full claim); unclear whether the Rs 8,025 already paid is to "
           "be adjusted, so recoverable is taken as Rs 4,16,975 with rupee scoring off (confidence: uncertain)."),

    A("AC310", "individual_mediclaim_gen#0312b", UIIC, "Hospitalization Benefit Policy", None, None,
      "High grade fever (child)", NONE, "unknown",
      ["[cl. 1.2 C] Clause cited by the TPA for the deduction (wording not quoted; the award reads it with the "
       "reasonable charges definition of the IRDA standardisation circular): " + RC],
      [("other", "Hospitalisation bill (all heads)", 15298, None)],
      [D(1, 3500, "Disallowed under cl. 1.2 C", "invalid", 3500, "cl. 1.2 C",
         "The insurer did not verify with the provider what its standard charges were, so the reasonable-charges "
         "deduction is unsupported.", "reasonable_customary")],
      15298, 11799, total=3500,
      facts=["The TPA quoted cl. 1.2 C without stating the provider's standard charges."],
      note="Second award in the segment; src suffixed 'b' as in step 5b. Award says Rs 3,500 deducted; claimed "
           "minus paid is Rs 3,499. Award says 'complaint admitted' without restating the amount."),
]

# ---- batch 4
CASES_B4 = [
    A("AC401", "mediclaim_2015_apr_sep#0012", "Insurer (not named in the award)", "Individual Health Insurance Policy",
      400000, 6, "Huge incisional hernia; surgery at a PPN hospital", NONE, "unknown",
      ["[Reasonable & customary] Per the insurer: deductions made under the reasonable clause (clause text not "
       "quoted in the award)."],
      [("other", "Hospitalisation bill (all heads; no break-up of deductions given)", 172581, 6)],
      [D(None, 24000, "Deductions under the reasonable clause (no bifurcation given to the insured or the Forum)",
         "invalid", 24000, "",
         "The treatment was at the insurer's own PPN hospital and the insurer could not explain or itemise the "
         "deductions, so they are unsupported.", "reasonable_customary", cite=False),
       D(None, 3213, "Registration charges, excess medicine bill claimed and non-medical items", "valid", 0, "",
         "Registration charges, medicines billed in excess and non-medical items may be deducted.", "non_payable",
         cite=False)],
      172581, 145368, total=24000,
      facts=["The insurer paid Rs 64,368 at settlement and a further Rs 81,000 after the complaint was filed.",
             "The insurer gave no break-up of the amount deducted, to the insured or to the Forum.",
             "The hospital is in the insurer's preferred provider network (PPN)."],
      note="Paid = Rs 64,368 + Rs 81,000. Balance in dispute Rs 27,213; award orders Rs 24,000 'after deduction of the "
           "registration charges, excess medicine bill claimed and non-medical items', so the Rs 3,213 line is derived "
           "by subtraction (confidence: uncertain on the split)."),

    A("AC402", "mediclaim_2015_apr_sep#0229", UIIC, "Mediclaim Policy", 300000, 2,
      "Supra-umbilical hernia; surgery", NONE, "unknown",
      ["[Sub-limit] Cataract, hernia, hysterectomy: actual expenses incurred or 25% of the sum insured, whichever is "
       "less.",
       "[Enhanced SI] Per the insurer: the enhanced sum insured does not apply to a disease pertaining to an earlier "
       "policy period (clause text not quoted in the award)."],
      [("procedure", "Hernia surgery (hospital bill)", 138000, 2)],
      [D(1, 75500, "Claim limited with reference to the sum insured before enhancement (disease said to pertain to an "
                   "earlier policy period)", "partially_valid", 12500, "Sub-limit",
         "Nothing on record shows the hernia existed before the sum insured was raised to Rs 3,00,000, so the limit "
         "is 25% of Rs 3,00,000 = Rs 75,000; only the expense above Rs 75,000 may be cut.", "sublimit")],
      138000, 62500, total=12500,
      facts=["The sum insured was enhanced to Rs 3,00,000 at the start of the current policy year; the surgery was "
             "done in that year.",
             "The discharge summary does not say the hernia pertained to an earlier period or that the patient was a "
             "known case of hernia."]),

    A("AC403", "mediclaim_2015_apr_sep#0328", UIIC, "Individual Health Insurance Policy-2010 (Gold)", 100000, 2,
      "CAD-angina; two stents implanted", NONE, "unknown",
      ["[IRDA health regulations] Under multiple indemnity policies the contribution clause does not apply; the "
       "insured may choose the insurer, who indemnifies per its own policy terms."],
      [("other", "Co-pay deducted by the first insurer under a group policy", 28680, None),
       ("other", "Other balance of the hospital bill not paid by the first insurer", 17015, None)],
      [D(1, 28680, "Co-pay amount deducted under the other policy is to be borne by the insured; not payable",
         "invalid", 28680, "",
         "This policy has no clause excluding a co-pay amount left unpaid under another policy, so the balance is "
         "payable under this policy's terms.", "copay", cite=False)],
      45695, 17015, total=28680,
      facts=["Total hospital bill Rs 3,03,815; the first insurer (group policy) paid Rs 2,58,120 and deducted "
             "Rs 28,680 as co-pay.",
             "The insured claimed only the unpaid balance of Rs 45,695 under this policy.",
             "The insurer's representative confirmed the policy has no specific co-pay condition."]),

    A("AC404", "mediclaim_book17#0383", "Insurer (not named in the award)", "Individual Mediclaim Policy", 500000, None,
      "Multiple uterine fibroids; MRI-guided focused ultrasound (MRgFUS), 3 sittings", NONE, "unknown",
      ["[cl. 3.12] Per the insurer: only reasonable and necessary expenses are payable, judged against the cost of "
       "treating a similar ailment (clause text not quoted in the award).",
       "[cl. 4.13] Exclusion cited by the insurer for procedures not approved (clause text not quoted in the award)."],
      [("procedure", "MRgFUS: 3 sittings with doctors' and anaesthetist's fees (billed under 'Investigations')",
        375000, None),
       ("other", "Other hospital charges", NA, None)],
      [D(None, 302066, "Restricted to Rs 1,00,000 as reasonable expenses, equal to the cost of a conventional "
                       "hysterectomy (cl. 3.12)", "invalid", 302066, "cl. 3.12",
         "The insurer accepted the procedure as covered; the policy has no guideline capping it at the cost of "
         "conventional surgery, so the restriction is not justified.", "reasonable_customary", exact=False)],
      None, 100000, total=302066, total_exact=False,
      facts=["Indoor case papers show fasting, anaesthesia for each sitting, catheterisation and monitoring until "
             "late night; hospitalisation was advised by the treating doctor.",
             "The sum insured of Rs 5,00,000 was available."],
      note="Award directs settlement of the balance 'eligible under the policy, subject to other terms, conditions "
           "and limits'; exact rupees not fixed. Balance claimed Rs 3,02,066; total claimed not stated."),

    A("AC405", "mediclaim_book17#0530", "Insurer (not named in the award)", "Mediclaim Policy", None, None,
      "Enteric fever, then a second admission for relapse of typhoid fever", NONE, "unknown",
      ["[Exclusion] Per the award: the exclusion clause allows the insurer to disallow service charges or any other "
       "charges levied by the hospital (clause number not given)."],
      [("other", "Hospital bill, first admission", 16549, None),
       ("non_medical", "Thermometer (first admission)", 125, None),
       ("other", "Hospital bill, second admission", 25034, 5)],
      [D(1, 3108, "20% surcharge on the hospital bill, not a medical expense (insurer's internal circular)",
         "invalid", 3108, "",
         "The bill shows no surcharge component and the hospital confirmed it abolished the surcharge; a deduction "
         "based on an internal circular not made known to the insured is unjustified.", "non_payable", cite=False),
       D(3, 4544, "20% surcharge on the hospital bill, not a medical expense (insurer's internal circular)",
         "invalid", 4544, "",
         "Same as the first admission: no surcharge is charged in the bill, so the deduction is unjustified.",
         "non_payable", cite=False)],
      47742, 39965, total=7652,
      facts=["The hospital wrote that it had abolished its 20% surcharge, service charge and ward charges, and that "
             "its bills have no surcharge component.",
             "Earlier the hospital had told the insurer it was merging the 20% surcharge into the individual bill "
             "components; the insured was not told of this.",
             "The insurer's 20% deduction rests on its internal circular to the TPA, not on the policy or proposal "
             "form."],
      note="Two claims in one award: claimed Rs 19,572 + Rs 28,170, paid Rs 16,339 + Rs 23,626 (summed). The text ends "
           "with the Forum's finding that the surcharge deduction is unjustified; the operative order is cut off "
           "(confidence: uncertain on the final order). Thermometer deduction (Rs 125) not ruled on and left out."),

    A("AC406", "individual_mediclaim_gen#0026", OIC, "Mediclaim Policy", None, None,
      "Cataract surgery (MICS)", NONE, "unknown",
      [NO_TERMS],
      [("procedure", "Cataract surgery (hospital bill)", 26879, None)],
      [D(1, 2879, "Miscellaneous charges; claim paid at the hospital's MICS package rate", "valid", 0, "",
         "The hospital's own package for MICS cataract surgery is Rs 24,000; paying Rs 24,000 is reasonable and "
         "customary under the policy and the agreed tariff.", "reasonable_customary", cite=False)],
      26879, 24000, total=0,
      facts=["The hospital's own package list shows MICS cataract surgery at Rs 24,000 and phaco at Rs 17,000."]),

    A("AC407", "individual_mediclaim_gen#0078", NIC, "Parivar Mediclaim Policy", None, None,
      "Adenotonsillectomy (coblation)", NONE, "unknown",
      ["[cl. 3.4] Medical expenses incurred up to 15 days before hospitalisation are part of the claim; "
       "post-hospitalisation limit 30 days."],
      [("procedure", "Adenotonsillectomy (paid at GIPSA package rate of Rs 38,000)", NA, None),
       ("other", "Coblator equipment charges (hospital bill summary shows Rs 7,500)", NA, None),
       ("other", "Pre-hospitalisation bills dated more than 15 days before admission", 7766, None)],
      [D(2, 8780, "Coblator not payable as per GIPSA package", "partially_valid", 7500, "",
         "The GIPSA package was not described in the policy terms and the insured was never told of it, so the "
         "coblator charge of Rs 7,500 in the hospital bill is payable.", "non_payable", cite=False),
       D(3, 7766, "Pre-hospitalisation expenses beyond 15 days before admission (cl. 3.4)", "valid", 0, "cl. 3.4",
         "The policy covers pre-hospitalisation expenses only up to 15 days before admission.",
         "pre_post_hospitalisation")],
      57698, 41152, total=7500,
      facts=["The GIPSA package details are not described in the policy terms; no consent form on the maximum "
             "payable under the package was signed before surgery.",
             "The hospital's bill summary lists the coblator as equipment charges of Rs 7,500."],
      note="Paid = Rs 38,000 + Rs 3,152 (pre/post-hospitalisation). Insurer's coblator deduction is Rs 8,780 but the "
           "award orders Rs 7,500 (the bill figure). The pre-hospitalisation deduction is upheld by implication: the "
           "award orders only the coblator amount."),

    A("AC408", "individual_mediclaim_gen#0204", OIC, "Mediclaim Policy", None, None,
      "Cataract surgery (MICS), both eyes, two admissions", NONE, "unknown", [NO_TERMS],
      [("procedure", "Cataract surgery, first eye (hospital bill)", 41201, None),
       ("procedure", "Cataract surgery, second eye (hospital bill)", 41201, None)],
      [D(1, 17201, "Restricted to GIPSA PPN package rate (Rs 24,000 per eye)", "invalid", 17201, "",
         "The insurer could not show that the insured was told of the GIPSA package, so it cannot limit the claim.",
         "reasonable_customary", cite=False),
       D(2, 17201, "Restricted to GIPSA PPN package rate (Rs 24,000 per eye)", "invalid", 17201, "",
         "The insurer could not show that the insured was told of the GIPSA package, so it cannot limit the claim.",
         "reasonable_customary", cite=False)],
      82402, 48000, total=34402,
      facts=["Neither the insurer nor the hospital told the insured about the GIPSA package before treatment."],
      note="Award directs payment of 'the difference of amount of claim'; relief sought was Rs 34,402 "
           "(Rs 82,402 - Rs 48,000)."),

    A("AC409", "individual_mediclaim_gen#0215", UIIC, "Individual Health Insurance Policy", None, None,
      "Right eye cataract surgery (phaco) with multifocal IOL", NONE, "unknown",
      ["[cl. 3.33] Reasonable and customary charges (wording not quoted in full; paraphrased in the award): " + RC],
      [("procedure", "Cataract surgery with multifocal lens (hospital bill)", 55794, None)],
      [D(1, 25000, "Multifocal lens / charges not reasonable and customary (cl. 3.33)", "invalid", 25000, "cl. 3.33",
         "The insurer produced no rate charts for the area and did not verify the provider's charges; no policy term "
         "bars a multifocal lens, which the surgeon advised.", "reasonable_customary")],
      55794, 30794, total=25000,
      facts=["The insurer produced no rate charts of other hospitals in the area.",
             "The insurer's representative agreed no policy clause excludes a multifocal lens.",
             "The insurer had earlier paid the left-eye claim with a multifocal lens; the surgeon advised it for the "
             "right eye."]),

    A("AC410", "individual_mediclaim_gen#0236", NIA, "Mediclaim Policy-2007", None, None,
      "Cataract (one eye) and cataract with aniridia ring (other eye); two admissions", NONE, "unknown",
      ["[cl. 2.7] Per the insurer: restriction on the claim amount for cataract surgery and for genetic disorders "
       "(clause text not quoted in the award)."],
      [("procedure", "Cataract surgeries of both eyes incl. aniridia ring (hospital bills)", 120203, None)],
      [D(1, 72203, "Restriction on cataract claim amount; aniridia is a genetic disorder (cl. 2.7)", "valid", 0,
         "cl. 2.7",
         "The cataract payment was as per policy terms and accepted by the insured; the aniridia ring treated a "
         "congenital iris condition, which the clause excludes.", "other")],
      120203, 48000, total=0,
      facts=["The treating doctor certified a highly pigmented iris in the right eye; an aniridia ring was used to "
             "reduce glare.",
             "The insurer's medical opinion is that the condition is congenital/genetic.",
             "The insured agreed to the cataract payment as per policy terms."],
      note="The two admissions fell under two consecutive policies; the award treats them together. The split of "
           "Rs 72,203 between the cataract restriction and the genetic-disorder ground is not given "
           "(confidence: uncertain on grounds; verdict clear: complaint failed)."),

    A("AC411", "individual_mediclaim_gen#0275", OIC, "Mediclaim Policy", None, 8,
      "Carcinoma sigmoid colon (earlier admissions for carcinoma rectum with liver metastasis)", NONE, "unknown",
      ["[cl. 1.2.1] Reimbursement of expenses for cancer treatment is restricted to 70% of the sum insured or actual "
       "expenses, whichever is less.",
       "[cl. 5.12] The insured may seek enhancement of sum insured; however, for claims for an ailment contracted or "
       "suffered during a preceding policy period, liability is only to the extent of the sum insured in force when "
       "it was contracted or suffered."],
      [("other", "Hospitalisation bill for cancer treatment", 123661, 8)],
      [D(1, 62113, "Cancer treatment restricted to 70% of the sum insured (cl. 1.2.1)", "valid", 0, "cl. 1.2.1",
         "The cancer limit applies; symptoms existed before the sum insured was enhanced and were not disclosed, so "
         "the lower sum insured governs (cl. 5.12).", "sublimit")],
      123661, 61548, total=0,
      facts=["The insured had three earlier admissions for cancer treatment before this admission.",
             "Symptoms (liquid stools for about 4 months) that led to the diagnosis were not disclosed when the sum "
             "insured was enhanced."]),

    A("AC412", "individual_mediclaim_gen#0316b", "Insurer (not named in the award)", "Mediclaim Policy", None, 1,
      "Left inguinal hernia; surgery", NONE, "unknown",
      ["[IRDA 2013 Annexure IV] (IRDA/HLT/CIR/036/02/2013, standardisation guidelines, "
       "Annexure IV): amounts charged by the hospital for razor, Betadine/hydrogen peroxide/spirit/disinfectants etc. "
       "are payable when prescribed for the patient."],
      [("consumables", "Gloves, Betadine, Sterilium, gauze and other charges", NA, None),
       ("other", "Other hospital charges", NA, None)],
      [D(1, 1968, "Amount payable not justified; gloves, Betadine, Sterilium, gauze not payable", "invalid", 1968,
         "IRDA 2013 Annexure IV",
         "Under the IRDA standardisation guidelines these items are payable when charged for the patient's "
         "treatment.", "non_payable")],
      50122, 48154, total=1968,
      note="Second of two awards in this segment (the first, a full repudiation, is not used). The award says only "
           "'the Forum admitted the complaint'; recoverable taken as the full Rs 1,968 disputed. Gold basis is a "
           "regulatory circular, not policy wording."),
]

# ---- batch 5
CASES_B5 = [
    A("AC501", "health_individual_apr2021#0000", STAR, "Family Health Optima Insurance Plan", 400000, 6,
      "COVID-19 (moderate)", ("room", 21500, 0), "unknown",
      ["[Room rent] Per the insurer: room rent, boarding and nursing limited to Rs 5,000 per day for a sum insured "
       "of Rs 4 lakhs (clause text not quoted in the award)."],
      [("room", "Room rent, boarding and nursing (6 days)", 129000, 6), ("doctor", "Professional fees", 30000, None),
       ("diagnostics", "Investigation charges (no break-up given)", 5875, None),
       ("pharmacy", "Medicines incl. injection Meropenem Rs 23,160", 30404, None),
       ("ppe", "Misc.: PPE kits", 100000, None), ("non_medical", "Food charges", 5000, None)],
      [D(1, 99000, "Room rent above eligible Rs 5,000 per day", "valid", 0, "",
         "Room, boarding and nursing are rightly limited to Rs 5,000 per day (Rs 30,000 for 6 days).", "room_cap",
         cite=False),
       D(3, 1175, "No break-up of investigation charges; 80% allowed", "valid", 0, "",
         "Not disturbed by the Ombudsman.", "other", cite=False),
       D(4, 23160, "Injection Meropenem not indicated for COVID-19", "invalid", 23160, "",
         "The injection appears in the GI Council guidelines for settling COVID-19 claims; no justification to "
         "disallow it.", "other", cite=False),
       D(5, 92800, "PPE kits allowed at Rs 1,200 per day", "partially_valid", 11040, "",
         "PPE kits are payable at a reasonable Rs 3,040 per day (Tamil Nadu CMCHIS tariff, moderate COVID): "
         "Rs 18,240 for 6 days less Rs 7,200 paid.", "reasonable_customary", cite=False),
       D(6, 5000, "Food charges not payable", "valid", 0, "",
         "Food is part of room/boarding, and the maximum room amount has already been paid.", "room_cap",
         cite=False)],
      300279, 78865, total=34200,
      facts=["The GI Council guidelines for settlement of COVID-19 claims mention injection Meropenem.",
             "Tamil Nadu Government CMCHIS tariff allows PPE kits at Rs 3,040 per day for moderate COVID-19 cases.",
             "The hospital allowed a discount of Rs 279, deducted from the settlement (not disputed)."],
      note="Award orders Rs 34,200 (23,160 + 11,040). Hospital discount Rs 279 left out of the deduction list."),

    A("AC502", "health_individual_apr2021#0001", STAR, "Family Health Optima Insurance Plan", 300000, 5,
      "COVID-19", ("room", 10000, 0), "unknown",
      ["[Room rent] Per the insurer: room, boarding and nursing limited to Rs 5,000 per day; other expenses such as "
       "professional fees and procedure charges are allowed in proportion to the eligible room rent (clause text "
       "not quoted in the award).",
       "[Pre-hospitalisation] Pre-hospitalisation expenses are covered (clause text not quoted in the award)."],
      [("room", "Room rent & nursing (5 days)", 50000, 5), ("doctor", "Professional fees", 32500, None),
       ("diagnostics", "Investigations incl. HIV, HCV, HBsAg, HbA1c, blood sugar (Rs 2,750)", 23429, None),
       ("pharmacy", "Medicines incl. Fabiflu Rs 3,500, Transpore Rs 125, Easyfix Rs 80", 62571, None),
       ("ppe", "Procedure charges: PPE kits Rs 60,000 and oxygen Rs 15,000", 75000, None),
       ("non_medical", "Registration Rs 1,500, diet Rs 10,000, establishment Rs 12,500, housekeeping Rs 17,500",
        41500, None),
       ("other", "Pre-hospitalisation: CT chest Rs 4,870, consultation Rs 400", 5270, None)],
      [D(1, 25000, "Room rent above Rs 5,000 per day", "valid", 0, "",
         "Room rent is rightly limited to Rs 5,000 per day.", "room_cap", cite=False),
       D(2, 16250, "Professional fees allowed proportionate to eligible room rent", "valid", 0, "",
         "Not disturbed; the Ombudsman applies the same 50% proportion.", "proportionate", cite=False),
       D(3, 2750, "Listed investigations not payable", "invalid", 2750, "",
         "The insurer cited no specific ground for disallowing these investigations.", "non_payable", cite=False),
       D(4, 3705, "Fabiflu, Transpore and Easyfix not payable", "partially_valid", 3500, "",
         "No explanation was given for disallowing Fabiflu (Rs 3,500), which is payable; the rest stands.",
         "non_payable", cite=False),
       D(5, 64500, "PPE kits allowed at Rs 1,200 per day; proportionate deduction", "partially_valid", 4600, "",
         "PPE at Rs 1,200 per day is inadequate; Rs 3,040 per day (CMCHIS) is reasonable: Rs 15,200 less 50% "
         "proportion = Rs 7,600, less Rs 3,000 already paid.", "reasonable_customary", cite=False),
       D(6, 41500, "Registration, diet, establishment, housekeeping not payable", "valid", 0, "",
         "Per-day charges belong to room, boarding and nursing, where the maximum is already paid.", "room_cap",
         cite=False),
       D(7, 1370, "CT chest limited to Rs 3,900 per GI Council guideline; consultation", "invalid", 1370, "",
         "GI Council guidelines are not binding; pre-hospitalisation expenses are payable in full.",
         "pre_post_hospitalisation", cite=False)],
      290270, 135195, total=12220,
      facts=["Tamil Nadu Government CMCHIS tariff allows PPE kits at Rs 3,040 per day."]),

    A("AC503", "health_individual_apr2021#0004", "ICICI Lombard General Insurance Co. Ltd.",
      "Health Insurance Policy (individual)", 400000, 7, "COVID-19", NONE, "unknown",
      ["[Non-payable items] Items in the policy's list of non-payable items are not paid (list not quoted in the "
       "award).",
       "[Ambulance] Ambulance charges payable up to the eligible amount under the policy (Rs 1,500 per the "
       "insurer)."],
      [("non_medical", "Registration charges", 100, None), ("non_medical", "Medical record charges", 500, None),
       ("other", "Infection control charges", 4000, None), ("non_medical", "N-95 mask", 250, None),
       ("non_medical", "Respirometer", 640, None), ("other", "Ambulance charges", 5000, None),
       ("ppe", "PPE kits at Rs 1,500 per day for 7 days", 10500, None),
       ("doctor", "Duty medical officer (DMO) charges at Rs 2,500 per day", 17500, 7),
       ("other", "Other hospital charges", 123442, None)],
      [D(1, 100, "Not payable", "valid", 0, "", "Non-payable item.", "non_payable", cite=False),
       D(2, 500, "Not payable", "valid", 0, "", "Non-payable item.", "non_payable", cite=False),
       D(3, 4000, "Infection control charges: housekeeping, not payable", "invalid", 4000, "",
         "No clause of the policy excludes infection control charges.", "non_payable", cite=False),
       D(4, 250, "Not payable", "valid", 0, "", "Non-payable item.", "non_payable", cite=False),
       D(5, 640, "Not payable", "valid", 0, "", "Non-payable item.", "non_payable", cite=False),
       D(6, 3500, "Ambulance limited to eligible Rs 1,500 (paid)", "valid", 0, "",
         "The eligible ambulance amount was paid.", "sublimit", cite=False),
       D(7, 4900, "PPE kits allowed at Rs 800 per day as goodwill", "invalid", 4900, "",
         "Rs 1,500 per day is within the Rs 3,040 per day CMCHIS allowance, so the full PPE cost is payable.",
         "reasonable_customary", cite=False),
       D(8, 17500, "DMO charges not payable", "invalid", 17500, "",
         "No clause of the policy excludes DMO charges.", "non_payable", cite=False)],
      161932, 130542, total=26400,
      facts=["Settlement was first restricted to GI Council COVID package rates; after the complaint the insurer "
             "paid a further Rs 76,739 and itemised only the deductions listed here.",
             "Tamil Nadu Government CMCHIS allows PPE kits at Rs 3,040 per day."],
      note="Paid = 52,303 + 1,500 ambulance + 76,739. Ambulance deduction shown net of the Rs 1,500 paid (sheet "
           "shows Rs 5,000). A separate claim for a family member in the same award (settled, no relief) is left "
           "out."),

    A("AC504", "health_individual_apr2021#0005", "Universal Sompo General Insurance Co. Ltd.",
      "IOB Health Care Plus Policy", 1000000, 4, "COVID-19", NONE, "unknown",
      [NO_TERMS,
       "[Coverage] Boarding expenses are covered by the policy (as noted by the Ombudsman; clause text not "
       "quoted)."],
      [("pharmacy", "Medicines & consumables", NA, None), ("doctor", "Professional fee", NA, None),
       ("diagnostics", "Investigations", NA, None),
       ("pharmacy", "Medicines without batch no., GST no. or expiry date", 692, None),
       ("non_medical", "Registration charges", 500, None), ("non_medical", "Diet charges", 3200, None),
       ("room", "Room and other charges", NA, None)],
      [D(1, 11928, "Excess over Government ceiling rates for COVID-19 patients", "invalid", 11928, "",
         "The Tamil Nadu ceiling rates are for CMCHIS and were never endorsed on the policy; the claim must be "
         "settled per policy terms.", "reasonable_customary", cite=False),
       D(2, 16000, "Excess over Government ceiling rates for COVID-19 patients", "invalid", 16000, "",
         "Government ceiling rates have no force under this policy.", "reasonable_customary", cite=False),
       D(3, 4020, "Excess over Government ceiling rates for COVID-19 patients", "invalid", 4020, "",
         "Government ceiling rates have no force under this policy.", "reasonable_customary", cite=False),
       D(4, 692, "Batch no., GST no., expiry date not available", "valid", 0, "", "Upheld.", "other",
         cite=False),
       D(5, 500, "Registration not payable", "valid", 0, "", "Registration charges are not payable.",
         "non_payable", cite=False),
       D(6, 3200, "Diet charges not payable", "invalid", 3200, "",
         "Diet is payable because boarding expenses are covered by the policy.", "non_payable", cite=False)],
      79340, 43000, total=35148,
      facts=["The policy carries no endorsement that COVID-19 claims will be settled at Government (CMCHIS) "
             "ceiling rates."]),

    A("AC505", "health_individual_apr2021#0009", NIA, "New India Asha Kiran Policy", 300000, 6,
      "COVID-19 (mild)", ("room", 12000, 0), "unknown",
      ["[Room rent] Room rent payable up to 1% of the sum insured per day (Rs 3,000 per day here).",
       "[Proportionate clause] In case of admission to a Room Rent/ICU/ICCU at rates exceeding the aforesaid "
       "limits, the reimbursement/payment of all other expenses incurred at the Hospital, with the exception of "
       "cost of medicines and implants, shall be effected in the same proportion as the admissible rate per day "
       "bears to the actual rate per day for Room Rent (including but not limited to boarding and nursing "
       "expenses)/ICU/ICCU charges.",
       "[Non-payable items] Non-medical/non-payable items are not paid (list not quoted in the award)."],
      [("room", "Room rent (6 days)", 72000, 6), ("doctor", "Consultation", 4000, None),
       ("doctor", "Consultation", 24000, None), ("non_medical", "Diet", 3920, None),
       ("diagnostics", "Investigations", 19300, None),
       ("pharmacy", "Pharmacy incl. masks, bedsheet, gloves, face shield and 6 barrier sets (PPE) at Rs 780",
        13899, None),
       ("non_medical", "Misc.: registration charge, discharge summary", 1264, None),
       ("other", "Pre-hospitalisation expenses", 4800, None),
       ("other", "Post-hospitalisation expenses incl. oxygen stabiliser Rs 5,500, glucometer Rs 1,110", 18906,
        None)],
      [D(1, 54000, "Room rent restricted to 1% of SI per day", "valid", 0, "",
         "Room rent is rightly restricted to Rs 3,000 per day.", "room_cap", cite=False),
       D(3, 18000, "Proportionate clause applied", "valid", 0, "",
         "Room rent claimed Rs 72,000 against eligible Rs 18,000; the proportionate deduction is in order.",
         "proportionate", cite=False),
       D(4, 2940, "Proportionate clause applied", "valid", 0, "", "Proportionate deduction is in order.",
         "proportionate", cite=False),
       D(5, 14475, "Proportionate clause applied", "valid", 0, "", "Proportionate deduction is in order.",
         "prop_on_diagnostics", cite=False),
       D(6, 8984, "Non-payable items: mask, bedsheet, gloves, face shield", "partially_valid", 4680, "",
         "The 6 barrier sets (Rs 4,680) are PPE kits, an essential disposable in COVID-19 treatment, well within the "
         "Rs 3,020 per day CMCHIS limit; as a pharmacy item no proportionate deduction applies.",
         "non_payable", cite=False),
       D(7, 1264, "Non-payable items", "valid", 0, "", "Upheld.", "non_payable", cite=False),
       D(9, 6610, "Oxygen stabiliser and glucometer not payable", "valid", 0, "", "Upheld.",
         "non_payable", cite=False),
       D(None, 1348, "Further deduction to match GI Council COVID rate (Rs 7,500 per day, mild case)", "invalid",
         1348, "", "The insurer's own reassessment under policy terms shows Rs 1,348 more payable; GI Council "
         "rates do not override the policy.", "reasonable_customary", cite=False)],
      162089, 54468, total=6028,
      facts=["Tamil Nadu Government CMCHIS limit for PPE kits in mild COVID-19 cases is Rs 3,020 per day.",
             "The insurer first settled per GI Council rates and later reassessed the claim under policy terms at "
             "Rs 55,816 (deduction sheet shown here)."],
      note="The award says the barrier sets are within the Rs 16,858 non-payable total and calls them a pharmacy "
           "item; placing them on the pharmacy line is an inference (confidence: uncertain). Rupee figures exact."),

    A("AC506", "health_individual_apr2021#0015", UIIC, "Family Medicare Policy 2014", 200000, 4,
      "COVID-19 post-infective sequelae, systemic hypertension", ("room incl. nursing and DMO", 6900, 0), "unknown",
      ["[cl. 1.2 A] Room, boarding and nursing expenses up to 1% of the sum insured per day (Rs 2,000 per day here).",
       "[Note 1 to cl. 1.2] Expenses under items 1.2 C and D are payable limited to the charges applicable to the "
       "entitled room category (paraphrased in the award)."],
      [("doctor", "Consultations (IP)", 6000, None), ("procedure", "Procedure charges (billed under labs)", 120, None),
       ("nursing", "Nursing charges", 6000, 4),
       ("doctor", "Consultations (IP) incl. DMO Rs 1,600", 5600, None),
       ("diagnostics", "Laboratory investigations", 9535, None),
       ("other", "Medical equipment: monitor", 4000, None), ("diagnostics", "Cardiology (ECG)", 250, None),
       ("non_medical", "Bio-medical waste charges", 1250, None),
       ("pharmacy", "Drugs & disposables incl. PPE kits and non-medical items Rs 7,395", 61547, None),
       ("room", "Inpatient service (COVID non-critical care) / room", 20000, 4),
       ("non_medical", "File/admission/documentation charges", 500, None),
       ("non_medical", "Food and beverages", 3185, None),
       ("diagnostics", "Pre-hospitalisation: CT chest Rs 4,500 and PPE/consumables Rs 500", 5000, None),
       ("diagnostics", "Pre-hospitalisation: COVID-19 IgG/IgM antibody", 1500, None),
       ("diagnostics", "Pre-hospitalisation: COVID test", 1500, None),
       ("doctor", "Pre-hospitalisation: consultation Rs 400 and registration Rs 100", 500, None)],
      [D(1, 4261, "Pro-rata deduction", "invalid", 4261, "Note 1 to cl. 1.2",
         "The note limits 1.2 C and D charges to those of the entitled room category, but the policy specifies no "
         "such charges; it does not permit a pro-rata cut.", "proportionate"),
       D(2, 86, "Pro-rata deduction", "invalid", 86, "Note 1 to cl. 1.2", "No pro-rata cut is permitted.",
         "proportionate"),
       D(3, 6000, "Pro-rata deduction", "valid", 0, "cl. 1.2 A",
         "Nursing, DMO, inpatient service, diet and bio-medical waste are together limited to 1% of SI per day "
         "(Rs 8,000 for 4 days).", "room_cap"),
       D(4, 4244, "Pro-rata deduction; DMO Rs 1,600", "partially_valid", 2644, "Note 1 to cl. 1.2",
         "Consultation is payable in full; the DMO charge falls under the room/nursing cap, already exhausted.",
         "proportionate"),
       D(5, 6772, "Pro-rata deduction", "invalid", 6772, "Note 1 to cl. 1.2",
         "Laboratory investigations are payable in full.", "proportionate"),
       D(6, 4000, "Monitor not payable", "valid", 0, "", "Monitor charges are not payable.", "non_payable",
         cite=False),
       D(7, 178, "Pro-rata deduction", "invalid", 178, "Note 1 to cl. 1.2", "ECG is payable in full.",
         "proportionate"),
       D(8, 1250, "Bio-medical waste charges not payable", "valid", 0, "cl. 1.2 A",
         "Falls within the room/nursing cap, already exhausted.", "room_cap"),
       D(9, 24195, "Non-medical items Rs 7,395; PPE paid at Rs 1,300 per day", "partially_valid", 6800, "",
         "Non-medical items stand; PPE kits are allowed at Rs 3,000 per day for 4 days (CMCHIS benchmark).",
         "reasonable_customary", cite=False),
       D(10, 12000, "Eligible Rs 2,000 per day for 4 days", "valid", 0, "cl. 1.2 A",
         "Room and associated charges are limited to 1% of SI per day.", "room_cap"),
       D(11, 500, "Documentation charges not payable", "valid", 0, "", "Not payable.", "non_payable", cite=False),
       D(12, 3185, "Diet charges not payable", "valid", 0, "cl. 1.2 A",
         "Diet falls within the room/boarding cap, already exhausted.", "room_cap"),
       D(13, 3696, "Pro-rata deduction; PPE Rs 500 not payable", "invalid", 3696, "Note 1 to cl. 1.2",
         "CT chest and PPE/consumables are payable in full as pre-hospitalisation expenses.", "proportionate"),
       D(14, 1065, "Pro-rata deduction", "invalid", 1065, "Note 1 to cl. 1.2",
         "Pre-hospitalisation test payable in full.", "proportionate"),
       D(15, 1065, "Pro-rata deduction", "invalid", 1065, "Note 1 to cl. 1.2",
         "Pre-hospitalisation test payable in full.", "proportionate"),
       D(16, 384, "Registration Rs 100 not payable; pro-rata deduction", "partially_valid", 284,
         "Note 1 to cl. 1.2", "Consultation is payable in full; registration is not payable.", "proportionate"),
       D(None, 1606, "Claim settled at GI Council COVID rates (Rs 52,000)", "invalid", 1606, "",
         "The claim must be settled per policy terms; the insurer's own open-billing assessment exceeds the "
         "amount paid.", "reasonable_customary", cite=False)],
      122487, 52000, total=24457,
      facts=["The policy does not specify the charges applicable to the entitled room category.",
             "Gross bill Rs 1,26,487 less a hospital discount of Rs 4,000 (claim Rs 1,22,487); the Ombudsman deducts "
             "the discount from the amount payable.",
             "The deduction sheet is the insurer's open-billing reassessment (Rs 53,606 approved); Rs 52,000 was "
             "actually paid under GI Council rates.",
             "Tamil Nadu CMCHIS benchmark for PPE kits: Rs 3,000 per day."],
      note="Line recoverables sum to Rs 28,457; the award's Rs 24,457 is after deducting the Rs 4,000 hospital "
           "discount. The Ombudsman regrouped heads: consultations 10,000 = lines 1 (6,000) + 4 less DMO (4,000) "
           "and the room group (32,035) = lines 3, 4-DMO, 8, 10, 12; mapping inferred but sums reconcile exactly "
           "(disallowed 46,030). Total is exact per the award (confidence: uncertain on per-line mapping)."),

    A("AC507", "health_individual_apr2021#0019", NIC, "National Mediclaim Policy", 500000, 5,
      "Left shoulder fracture dislocation with diabetes and hypertension; open reduction and internal fixation with "
      "plate", NONE, "unknown",
      ["[cl. 3.23] Preferred Provider Network (PPN) means a network of hospitals which have agreed to a cashless "
       "packaged pricing for certain procedures for the insured person. Reimbursement of expenses incurred in PPN "
       "for the procedures (as listed under the PPN package) shall be subject to the rates applicable to PPN "
       "package pricing.",
       "[Room charges] Room, boarding including nursing care, RMO charges and administration charges for IV "
       "fluids/blood transfusion/injection up to 1% of the sum insured per day, maximum Rs 5,000 (paraphrased in "
       "the award)."],
      [("other", "ER assessment and treatment charges", 1850, None),
       ("diagnostics", "HIV, HBsAg investigations", 4851, None), ("non_medical", "Non-medical item", 220, None),
       ("consumables", "OT consumables", NA, None), ("doctor", "Consultation", NA, None),
       ("room", "Room charges", NA, None), ("pharmacy", "Pharmacy", NA, None), ("diagnostics", "X-ray", NA, None),
       ("non_medical", "Processing fee", 682, None), ("non_medical", "Nutritional assessment", 450, None),
       ("implants", "Implant (plate)", 22186, None),
       ("other", "Surgery and other charges (PPN package Rs 1,30,000 paid)", NA, None)],
      [D(1, 1850, "ER assessment charges not payable", "invalid", 1850, "",
         "ER assessment and treatment charges are payable.", "non_payable", cite=False),
       D(2, 4851, "HIV, HBsAg investigations not payable", "invalid", 4851, "",
         "Not among the deductions sustained on open-billing assessment.", "non_payable", cite=False),
       D(3, 220, "Non-medical expenses", "valid", 0, "", "Non-medical item, not payable.", "non_payable",
         cite=False),
       D(4, 10461, "Non-medical (OT consumables)", "partially_valid", 3392, "",
         "Only listed non-medical consumables are not payable; the rest is payable on open billing.",
         "non_payable", exact=False, cite=False),
       D(5, 3300, "Consultation included under PPN package", "invalid", 3300, "cl. 3.23",
         "The PPN tariff cannot be imposed when the hospital itself did not abide by it and the treating doctor "
         "explained the extra cost; the claim is settled on open billing.", "reasonable_customary"),
       D(6, 6000, "Room charges included under PPN package", "partially_valid", 5000, "cl. 3.23",
         "Open billing applies; only room rent above the eligibility (Rs 1,000) is deducted.", "room_cap",
         exact=False),
       D(7, 8744, "Pharmacy included under PPN package", "invalid", 8744, "cl. 3.23",
         "Open billing applies.", "reasonable_customary"),
       D(8, 1100, "X-ray included under PPN package", "invalid", 1100, "cl. 3.23", "Open billing applies.",
         "reasonable_customary"),
       D(9, 682, "Non-medical (processing fee)", "valid", 0, "", "Claim processing fee is not payable.",
         "non_payable", cite=False),
       D(10, 450, "Non-medical (nutritional assessment)", "valid", 0, "",
         "Diet is payable but the per-day room limit is already exhausted.", "room_cap", exact=False,
         cite=False)],
      209607, 171949, total=28236,
      facts=["Emergency admission after a fall; the treating doctor certified a complex 4-hour surgery, high surgical "
             "risk and a longer stay, explaining billing above the PPN package.",
             "The PPN declaration signed at admission stated an estimate of Rs 2,50,000 (actual cost was lower) and "
             "named no item to be borne by the insured."],
      note="Award: payable Rs 2,00,185 less Rs 1,71,949 paid = Rs 28,236. Mapping of the open-billing deductions "
           "(non-medical consumables 7,069; food 451; room 1,000) back to the insurer's original lines is inferred; "
           "line sum Rs 28,237 vs award Rs 28,236 (food 451 vs nutritional assessment 450). Pre/post-hospitalisation "
           "deduction of Rs 4,880 mentioned by the insurer was not decided and is left out "
           "(confidence: uncertain on per-line rupees)."),

    A("AC508", "health_individual_apr2021#0087", UIIC, "Mediclaim Policy", 500000, 1,
      "Space-occupying lesion of left thigh; excision under general anaesthesia", NONE, "unknown",
      ["[cl. 1.2 Note 2] No payment shall be made under 1.2 C other than as part of the hospitalisation bill. Bills "
       "raised by the surgeon or anaesthetist and paid directly, not forming part of the hospital bill, shall be "
       "paid only if the receipt carries a pre-receipted number and payment is made by cheque/credit card/debit "
       "card or digital/online transfer."],
      [("surgeon", "Surgeon's fee paid directly in cash (outside the hospital bill; receipt produced)", 30000, None),
       ("other", "Hospital bill and doctor's fees paid by card", 22055, None)],
      [D(1, 30000, "Doctor's fee paid in cash, not part of hospital bill (cl. 1.2 Note 2)", "valid", 0,
         "cl. 1.2 Note 2", "Fees paid directly outside the hospital bill are payable only if paid by cheque, card "
         "or digital transfer; a cash payment is not covered.", "other")],
      52055, 20145, total=0,
      note="Remaining deduction of Rs 1,910 not itemised in the award and left out."),

    A("AC509", "health_individual_apr2021#0098", STAR, "Family Health Optima Insurance Plan", 500000, 11,
      "COVID-19 pneumonia with moderate to severe ARDS (on NIV)", NONE, "unknown",
      ["[Exclusion 22] The company shall not be liable to make any payments under this policy in respect of any "
       "expenses whatsoever incurred by the insured person in connection with or in respect of Unconventional, "
       "Untested, Unproven, Experimental therapies."],
      [("pharmacy", "Medicines and consumables incl. injection Ulinastatin (Ulicrit) Rs 83,942", 314380, None),
       ("other", "Composite package: excess nursing, bio-medical waste, physiotherapy", 10350, None),
       ("diagnostics", "Investigations & consumables incl. HGT, RBS", 72314, None),
       ("other", "Room and other hospital charges", 51650, None)],
      [D(1, 83942, "Injection Ulinastatin: unproven therapy (exclusion 22)", "invalid", 83942, "Exclusion 22",
         "The drug was given by the treating doctor for moderate to severe ARDS (hospital letter on file); the "
         "patient cannot choose the line of treatment.", "other"),
       D(1, 52240, "Non-medicals and disposables not payable", "valid", 0, "", "Not disputed before the Ombudsman.",
         "non_payable", cite=False),
       D(2, 10350, "Excess nursing, BMW, physio charges not payable", "valid", 0, "",
         "Not disputed before the Ombudsman.", "non_payable", cite=False),
       D(3, 3785, "HGT, RBS not payable", "valid", 0, "", "Not disputed before the Ombudsman.", "non_payable",
         cite=False)],
      448694, 298377, total=83942,
      facts=["Hospital letter: patient deteriorated with rising oxygen need, went on NIV, ABG showed moderate to "
             "severe ARDS; Ulinastatin, an immune modulator used in ARDS, was started.",
             "The insurer also paid a Rs 6,400 daily cash benefit for taking a shared room (not part of the bill "
             "settlement)."],
      note="Insurer's sheet gives a single medicines deduction of Rs 1,36,182; split into Ulinastatin Rs 83,942 and "
           "the remaining Rs 52,240. Other deductions upheld by implication (award is full and final for "
           "Rs 83,942)."),

    A("AC510", "health_individual_apr2021#0113", OIC, "Happy Family Floater 2015 (Diamond Plan)", 1200000, 1,
      "Right eye cataract surgery", ("day care", 0, 0), "unknown",
      ["[Reasonable & customary] Per the insurer, the claim was settled as per the reasonable & customary charges "
       "clause using the GIPSA PPN package rate (clause text not quoted in the award)."],
      [("surgeon", "Surgeon's professional fees (in composite bill)", 30000, None),
       ("other", "Anaesthetist fee and IOL (rest of composite bill)", 8000, None),
       ("other", "Other hospital charges", 16201, None)],
      [D(1, 30000, "Surgeon's fees above GIPSA PPN package; reasonable & customary", "partially_valid", 25799, "",
         "The policy has no cataract cap and the insured was never told of GIPSA rates; a reasonable claim amount "
         "is Rs 50,000, so Rs 25,799 more is payable.", "reasonable_customary", exact=False, cite=False)],
      54201, 24201, total=25799, total_exact=False,
      facts=["The policy gives no capping for cataract surgery.",
             "No document on record shows the GIPSA PPN rates were communicated to the insured.",
             "The hospital is in the insurer's PPN list."],
      note="Composite bill (surgeon, anaesthetist, IOL) Rs 38,000; remaining split inferred from claim Rs 54,201."),
]


CASES = [c for c in CASES_B1 + CASES_B2 + CASES_B3 + CASES_B4 + CASES_B5 if c["id"] not in DROPPED]


def main():
    aw.CASES = CASES
    aw.OUT = ROOT / "data" / "awards_third"
    aw.main()


if __name__ == "__main__":
    main()
