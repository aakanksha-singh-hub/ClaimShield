"""Step 5b: a second, blind real-world test set from the award candidates not used in step 5.

Why: the follow-up run's data mix was designed after error analysis on the 35-award set (release/confusion.md),
so that set is no longer a fully blind test for the follow-up. These 29 cases were encoded on 2026-12-10, before any
model was run on them, from the remaining candidates in raw/awards/candidates.jsonl (GIC Ombudsman award
compilations 2012-13 and 2015-16). Same schema, pseudonymisation and gold mapping as step 5 (see that docstring).

Candidates not used (12 of 41): ex gratia or mediated settlements, awards that only direct a re-assessment without
an amount, a motor claim, duplicate segments, and texts whose amounts do not reconcile.

Run:  python scripts/05b_awards_blind.py   -> data/awards_blind/awards.jsonl, awards_sft.jsonl, awards_cards.md
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("awards5", ROOT / "scripts" / "05_awards_testset.py")
aw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(aw)
A, D, NA = aw.A, aw.D, aw.NA
NIA, NIC, OIC, UIIC = aw.NIA, aw.NIC, aw.OIC, aw.UIIC
STAR, AMH = "Star Health & Allied Insurance Co. Ltd.", "Apollo Munich Health Insurance Co. Ltd."
RC, ROOM1, NOTE_ENT, PROP_ALL = aw.RC, aw.ROOM1, aw.NOTE_ENT, aw.PROP_ALL
CAT = "[cl. 1.2.1(a)] Cataract: actual expenses incurred or 25% of the sum insured, whichever is less."
NO_TERMS = "[Policy] Clause text not quoted in the award; the insurer said the claim was settled as per policy terms."
NONE = ("not stated", 0, 0)

CASES = [
    A("AB01", "mediclaim_2015_apr_sep#0014", OIC, "Mediclaim Policy", None, None,
      "Left eye cataract surgery with intraocular lens", NONE, "unknown",
      ["[cl. 13.1] Reasonable, customary and necessary expenses only (definition per the IRDA 2013 standardisation circular, as quoted in the award): " + RC,
       "[Pre/post-hospitalisation] Relevant medical expenses up to 30 days before admission and 60 days after "
       "discharge are payable."],
      [("pharmacy", "Pharmacy and consultant bills dated outside 30 days before / 60 days after admission", 505, None),
       ("other", "Cataract surgery: surgeon, OT, anaesthesia, lens, medicines and room", 37995, None)],
      [D(2, 16742, "Not reasonable and customary (cl. 13.1)", "invalid", 16742, "cl. 13.1",
         "The insurer did not establish what the reasonable charge was (no rate charts or comparison with similar "
         "hospitals), so the cut is unsupported.", "reasonable_customary"),
       D(1, 505, "Expenses outside the pre/post-hospitalisation period", "valid", 0, "",
         "Bills outside the 30-day pre- and 60-day post-hospitalisation window are not payable.", "other", cite=False)],
      38500, 21253, total=16742,
      facts=["The insurer produced no rate charts or comparison of charges at similar hospitals in the area."]),

    A("AB02", "mediclaim_2015_apr_sep#0041", NIA, "Mediclaim Policy", 225000, 1,
      "Right eye cataract surgery (day care)", NONE, "unknown", [CAT],
      [("procedure", "Cataract surgery (hospital bill)", 35524, None)],
      [D(1, 14593, "Restricted to PPN package rate of Rs 20,500", "invalid", 14593, "cl. 1.2.1(a)",
         "Rs 35,524 is below the cataract limit (25% of Rs 2,25,000 = Rs 56,250), and the PPN agreement was never "
         "disclosed to the insured, so the cut to the package rate is unsupported.", "sublimit")],
      35524, 20931, total=14593,
      facts=["The hospital is in the insurers' preferred provider network (PPN); its PPN package for this surgery "
             "is Rs 20,500 under an agreement between the hospital and the TPA.",
             "The insured was not given the PPN hospital list or told of the package rate before treatment."]),

    A("AB03", "mediclaim_2015_apr_sep#0050", OIC, "Mediclaim Policy", None, 2,
      "Dermoid cyst / lipoma of forehead; excision biopsy", NONE, "unknown", ["[Reasonable & customary] " + RC],
      [("other", "Hospitalisation for excision biopsy (all heads)", 40823, 2)],
      [D(1, 14716, "Reasonable & customary: could be done as day care; PPN hospital", "partially_valid", 12982, "",
         "Reasonable and customary charges were not established with any rate evidence; the Ombudsman ordered "
         "Rs 12,982 paid.", "reasonable_customary", exact=False, cite=False)],
      40823, 26107, total=12982, total_exact=False,
      facts=["The insurer produced no comparative rate charts and no proof that the PPN agreement was given to the "
             "insured."]),

    A("AB04", "mediclaim_2015_apr_sep#0053", AMH, "Health Insurance Policy", 200000, 1,
      "Left eye cataract surgery (day care)", NONE, "unknown", [CAT],
      [("procedure", "Cataract surgery with lens (hospital bill)", 52500, None)],
      [D(1, 19403, "Deductions under various heads (reasonable & customary)", "partially_valid", 16903,
         "cl. 1.2.1(a)", "The cataract clause pays actual cost up to 25% of the Rs 2,00,000 sum insured (Rs 50,000); "
         "only the Rs 2,500 above that limit may be cut.", "sublimit")],
      52500, 33097, total=16903,
      facts=["The policy says nothing on the type, rate or quality of lens to be used."]),

    A("AB05", "mediclaim_2015_apr_sep#0064", NIA, "Mediclaim Policy", None, 10,
      "Squamous cell carcinoma of cervix; surgery", NONE, "unknown", [NOTE_ENT],
      [("other", "Hospitalisation bill incl. surgeon's fee of Rs 30,000 said to be paid by cheque", 140908, 10)],
      [D(1, 32765, "Surgeon/anaesthetist fees restricted (payment not proved); other charges at entitled room "
                   "category (Note to cond. 2)", "valid", 0, "cl. 2.3/2.4 Note",
         "Payment of the surgeon's fee was not proved, and the note to condition 2 fixes the rates for charges "
         "under 2.3 and 2.4.", "other")],
      140908, 108143, total=0,
      facts=["The Rs 30,000 cheque to the surgeon does not appear in the bank statement and the bill carries no "
             "cheque details."]),

    A("AB06", "mediclaim_2015_apr_sep#0067", NIA, "Mediclaim Policy", None, 33,
      "Non-healing wound of right knee with septicaemia; skin grafting", NONE, "unknown",
      ["[Reasonable & customary] " + RC],
      [("other", "Hospitalisation bill (all heads)", 209417, 33)],
      [D(1, 32212, "Reasonable & customary / no active line of treatment in later days", "invalid", 32212, "",
         "Treatment continued until discharge, and the policy has no 'active line of treatment' clause; the "
         "deduction is unsupported.", "other", cite=False)],
      209417, 177205, total=32212,
      facts=["Indoor case papers show day-wise treatment (skin grafting, regular dressing, monitoring) until "
             "discharge.",
             "The TPA cited the reasonable & customary clause; the insurer's office cited 'no active line of "
             "treatment', which is not a clause of the policy."]),

    A("AB07", "mediclaim_2015_apr_sep#0083", UIIC, "Mediclaim Policy", None, 2,
      "Left ear adhesive otitis; ear surgery", NONE, "unknown", ["[Reasonable & customary] " + RC],
      [("other", "Instrument charges", 3250, None), ("surgeon", "Surgeon's charges", NA, None),
       ("anaesthesia", "Anaesthetist's fee (separate receipt)", 4000, None),
       ("other", "Other hospital charges", NA, None)],
      [D(1, 3250, "Instrument charges not payable separately", "invalid", 3250, "",
         "No policy term makes instrument charges part of surgeon or OT charges.", "non_payable", cite=False),
       D(2, 2000, "Surgeon's charges above reasonable & customary", "invalid", 2000, "",
         "No rate evidence showed what was reasonable, so the cut is arbitrary.", "reasonable_customary",
         cite=False),
       D(3, 4000, "Anaesthetist fee not part of the hospital bill", "invalid", 4000, "",
         "Anaesthesia was needed for the surgery; the fee is a hospitalisation expense even though paid directly.",
         "other", cite=False)],
      52080, 42324, total=9250,
      facts=["The policy does not say that instrument charges are included in surgeon or OT charges.",
             "There was no in-house anaesthetist; the anaesthetist called by the surgeon was paid directly by the "
             "patient against a separate receipt."],
      note="A further Rs 506 deducted was not disputed and is left out."),

    A("AB08", "mediclaim_2015_apr_sep#0086", UIIC, "Mediclaim Policy", 500000, 1,
      "Right eye cataract surgery (day care)", NONE, "unknown", [CAT, "[cl. 3.23] Reasonable & customary"" (standard IRDAI definition; clause wording not quoted in the award): " + RC],
      [("procedure", "Cataract surgery with lens (hospital bill)", 119000, None)],
      [D(1, 61775, "Not reasonable & customary (cl. 3.23)", "invalid", 61775, "cl. 1.2.1(a)",
         "Rs 1,19,000 is within the cataract limit (25% of Rs 5,00,000 = Rs 1,25,000); the specific cataract clause "
         "governs.", "reasonable_customary")],
      119000, 57225, total=61775,
      facts=["The policy says nothing on the type, rate or quality of lens to be used."]),

    A("AB09", "mediclaim_2015_apr_sep#0113", NIC, "National Mediclaim Policy", None, None,
      "Fracture neck of femur (left); surgery", NONE, "unknown",
      ["[Coverage] Medical expenses of the hospitalisation for the illness or injury, including investigations, "
       "are payable."],
      [("diagnostics", "MRI (lumbar spine and knee, with hip screening)", 8000, None),
       ("other", "Other hospitalisation expenses", 58565, None)],
      [D(1, 8000, "MRI not related to the ailment", "invalid", 8000, "",
         "The MRI was advised by the treating doctor to find the cause of pain linked to the fracture; it is a "
         "relevant expense.", "other", cite=False)],
      66565, 58565, total=8000,
      facts=["The patient had persistent pain in back, knee and hip and could not walk; the treating doctor advised "
             "the MRI and later certified that it was needed."],
      note="Coverage line paraphrases standard Mediclaim wording, not quoted in the award (confidence: uncertain)."),

    A("AB10", "mediclaim_2015_apr_sep#0145", OIC, "Sampoorna Suraksha Bima Policy", None, 1, "Cataract surgery",
      NONE, "unknown", ["[cl. 3.11] Reasonable & customary"" (standard IRDAI definition; clause wording not quoted in the award): " + RC],
      [("surgeon", "Surgeon/physician charges", 6500, None),
       ("consumables", "Viscot injection used during surgery", 1600, None),
       ("other", "Room, consumables and other charges", 14394, None)],
      [D(1, 2543, "Surgeon/physician charges above reasonable & customary (cl. 3.11)", "invalid", 2543, "cl. 3.11",
         "A surgeon's fee of Rs 6,500 is reasonable; the cut has no basis.", "reasonable_customary"),
       D(2, 1600, "Viscot injection: consumable, not payable", "invalid", 1600, "",
         "The injection was used in the surgery; it is a payable medical expense.", "non_payable", cite=False),
       D(3, 1425, "Consumables and room rent: reasonable & customary (cl. 3.11)", "valid", 0, "cl. 3.11",
         "Not disturbed by the Ombudsman.", "reasonable_customary")],
      22494, 16925, total=4143,
      facts=["The insurer did not produce the policy terms containing its reasonable & customary clause."],
      note="Award text names one insurer as issuer and another as respondent; the respondent is used. D3 (Rs 1,425) is "
           "upheld by implication; claimed minus paid is Rs 5,569 against the award's Rs 5,568."),

    A("AB11", "mediclaim_2015_apr_sep#0244", NIC, "Parivar Mediclaim Policy", None, 1,
      "Cataract surgery by femtosecond laser", NONE, "unknown",
      ["[Reasonable & customary] Only reasonable and customary expenses are admissible."],
      [("procedure", "Cataract surgery (femtosecond laser)", 95000, None)],
      [D(1, 61000, "Restricted to GIPSA PPN package for MICS (Rs 34,000); reasonable & customary", "invalid", 61000,
         "", "The policy sets no cataract maximum and the insured was never told only MICS was covered; the expense "
         "is payable less any non-payable items.", "reasonable_customary", exact=False, cite=False)],
      95000, 34000, total=61000, total_exact=False,
      facts=["The policy states no maximum amount for cataract surgery.",
             "The insured was never told that only the MICS package rate would be covered."],
      note="Award orders payment as admissible after non-payable items; exact rupees not fixed."),

    A("AB12", "mediclaim_2015_apr_sep#0258", NIA, "Mediclaim Policy", 300000, 7, "Brain surgery",
      ("room above entitlement", 0, 0), "unknown",
      ["[Room rent] Per the insurer: room rent eligibility 1% of sum insured per day (Rs 3,000/day), inclusive of "
       "nursing; other charges paid in proportion to eligible room rent (clause text not quoted in the award)."],
      [("room", "Room rent and nursing (7 days)", NA, 7),
       ("other", "Consultation, surgeon, tests and other charges", NA, None)],
      [D(None, 204133, "Paid in proportion to eligible room rent", "partially_valid", 14384, "",
         "The insurer applied 35.29% against the asserted 40% ratio and could not explain the difference, which "
         "is payable.", "proportionate", exact=False, cite=False)],
      362546, 158413, total=14384, total_exact=False,
      facts=["The complainant asserts the eligible ratio is 40%; the insurer paid 35.29% of the other charges and "
             "could not explain the difference."]),

    A("AB13", "mediclaim_2015_apr_sep#0274", NIA, "Mediclaim Policy", 250000, 3, "Capsule endoscopy investigation",
      ("room above Rs 2,500/day", 0, 0), "unknown",
      ["[cl. 3.1] Room rent up to 1% of sum insured per day (Rs 2,500/day). " + PROP_ALL],
      [("consumables", "Capsule endoscope", 28224, None),
       ("diagnostics", "Capsule endoscopy procedure charges", 4840, None),
       ("other", "Room, CT scan, medicines and other charges", 65479, None)],
      [D(None, 64374, "All other expenses paid in proportion to eligible room rent", "partially_valid", 28224,
         "cl. 3.1", "The capsule endoscope is a consumable medicine, and medicines are exempt from the proportionate "
         "clause; it must be paid. The rest of the reduction stands.", "proportionate", exact=False)],
      98543, 34169, total=28224, total_exact=False,
      note="Award orders the capsule endoscope settled; the cut on that line is not itemised, so rupees are not "
           "scored (figure shown is an upper bound)."),

    A("AB14", "mediclaim_book17#0454", UIIC, "Mediclaim Policy", None, 4, "Gall bladder stones; cholecystectomy",
      NONE, "unknown", [NO_TERMS],
      [("procedure", "Package charges", NA, None), ("diagnostics", "Investigations", NA, None),
       ("consumables", "OT consumables", NA, None), ("other", "Other items", NA, None)],
      [D(1, 5843, "Deduction: package charges", "invalid", 5843, "", "Deduction not called for.", "other",
         cite=False),
       D(2, 301, "Deduction: investigation charges", "invalid", 301, "", "Deduction not called for.", "other",
         cite=False),
       D(3, 5563, "Deduction: OT consumables", "invalid", 5563, "", "Deduction not called for.", "non_payable",
         cite=False)],
      56025, 42236, total=11707,
      note="Insurer reasons are not given in the award; only the deduction heads. The other Rs 2,082 of deductions "
           "is not ruled on and is left out."),

    A("AB15", "mediclaim_book17#0458", UIIC, "Mediclaim Policy", 500000, 10,
      "Heart attack; coronary bypass surgery (package)", ("room @ Rs 9,500/day", 9500, 0), "unknown",
      ["[Room rent] Room rent up to 1% of sum insured per day (Rs 5,000/day); the claim is settled with reference "
       "to the entitled room category."],
      [("procedure", "Bypass surgery package (Rs 9,500/day room category)", 292000, None),
       ("other", "Other approved expenses", 23564, None)],
      [D(1, 107290, "Package reduced in proportion to entitled room rent", "partially_valid", 40290, "",
         "The hospital's package for the entitled room category is Rs 2,25,000, so only Rs 67,000 of the package "
         "may be cut.", "proportionate", exact=False, cite=False)],
      315564, 198103, total=40290, total_exact=False,
      facts=["The hospital certified that its bypass package for the entitled Rs 5,000/day room category is "
             "Rs 2,25,000."],
      note="Award: pay Rs 2,25,000 less the amount already paid. Recoverable is Rs 26,897 to Rs 40,290 depending on "
           "what 'already paid' covers (shown: package basis, Rs 1,84,710); Rs 10,171 of other deductions not "
           "itemised. Rupees not scored."),

    A("AB16", "mediclaim_book17#0464", UIIC, "Mediclaim Policy", None, 4, "Surgery at a nursing home", NONE,
      "unknown", [NO_TERMS],
      [("procedure", "Procedure charges", NA, None), ("pharmacy", "Pharmacy", NA, None),
       ("other", "Other charges", NA, None)],
      [D(None, 17889, "Procedure and pharmacy deductions; original receipt of Rs 15,000 not produced",
         "partially_valid", 12800, "", "The deductions on procedure and pharmacy were not justified; Rs 12,800 is "
         "payable.", "other", exact=False, cite=False)],
      47047, 29158, total=12800, total_exact=False),

    A("AB17", "mediclaim_book18#0040", OIC, "Group Mediclaim Policy", None, None, "Knee replacement", NONE,
      "unknown", ["[Exclusion] This disease (joint replacement) is excluded during the first year of the policy."],
      [("other", "Knee replacement hospitalisation", 171000, None)],
      [D(None, 171000, "Excluded under the first-year exclusion", "valid", 0, "Exclusion (first year)",
         "The treatment falls in the first policy year, during which this disease is excluded.", "waiting_period")],
      171000, 0.0, total=0,
      facts=["This is the first year of the group policy; earlier individual policies were with other insurers."]),

    A("AB18", "mediclaim_book18#0320", STAR, "Health Insurance Policy", 200000, None,
      "Cardiovascular disease (heart patient, senior citizen)", NONE, "unknown",
      ["[Sub-limit] Cardiovascular disease: maximum liability Rs 1,50,000.",
       "[Post-hospitalisation] Post-hospitalisation expenses are payable."],
      [("other", "Hospitalisation bill", 366749, None), ("other", "Post-hospitalisation expenses", 5143, None)],
      [D(1, 274014, "Restricted to cardiovascular limit and co-pay", "valid", 0, "", "Settled as per policy terms.",
         "sublimit", cite=False),
       D(2, 5143, "Post-hospitalisation expenses not considered", "invalid", 5143, "",
         "Post-hospitalisation expenses are payable and were not considered.", "other", cite=False)],
      371892, 92735, total=5143,
      note="Split of the claim into hospitalisation and post-hospitalisation bills assumed (confidence: uncertain); "
           "the CVD limit is as stated by the insurer."),

    A("AB19", "mediclaim_book18#0324", NIA, "Mediclaim Policy", 100000, 30,
      "Prolonged hospitalisation (patient died in hospital)", NONE, "unknown",
      ["[Sum insured] Claims are payable up to the sum insured."],
      [("other", "Hospitalisation bill (30 days)", 400000, 30)],
      [D(None, 315985, "Some reports not submitted", "partially_valid", 15985, "",
         "The claim must be paid up to the Rs 1,00,000 sum insured; missing papers do not justify paying less.",
         "other", cite=False)],
      400000, 84015, total=15985,
      facts=["The insurer gave no details of its deductions."]),

    A("AB20", "mediclaim_book18#0356", NIA, "Mediclaim Policy", None, 3, "Gall bladder surgery", NONE, "unknown",
      [NO_TERMS], [("other", "Hospitalisation bill", 49673, 3)],
      [D(None, 5323, "Deductions as per policy terms (various heads)", "partially_valid", 3226, "",
         "Deductions were made without sufficient reasons; Rs 3,226 is payable.", "other", exact=False, cite=False)],
      49673, 44350, total=3226, total_exact=False,
      facts=["The insurer's process sheet gives no sufficient reasons for the deductions."]),

    A("AB21", "mediclaim_book18#0362", STAR, "Health Insurance Policy", None, None,
      "Sudden illness; admitted on doctor's advice", NONE, "unknown", [NO_TERMS],
      [("other", "Hospitalisation bill", 92516, None)],
      [D(None, 50037, "Stay restricted to 7 days; various heads disallowed", "partially_valid", 49198, "",
         "No reason was shown for restricting the stay to 7 days; the whole stay is payable (Rs 91,677 in all).",
         "other", exact=False, cite=False)],
      92516, 42479, total=49198, total_exact=False,
      facts=["The insurer restricted the stay to 7 days without a stated reason; reasons for the other disallowed "
             "heads are vague."]),

    A("AB22", "mediclaim_book18#0446", UIIC, "Mediclaim Policy", None, None, "Hospitalisation (diagnosis not stated)",
      NONE, "unknown", [NO_TERMS], [("other", "Hospitalisation bill", 328903, None)],
      [D(None, 216920, "Claim restricted to 35% after review", "partially_valid", 216250, "",
         "No reason was given for paying only 35%; the deduction is unsupported.", "other", exact=False,
         cite=False)],
      328903, 111983, total=216250, total_exact=False,
      facts=["The insurer gave no reasons for paying 35%, even when asked at the hearing."]),

    A("AB23", "mediclaim_book18#0462", AMH, "Health Insurance Policy", None, None,
      "Continuous hospital stay billed as two admissions", NONE, "unknown",
      ["[Room rent] The policy has no room-rent cap."],
      [("room", "Room rent (second bill)", NA, None), ("other", "Other charges (second bill)", NA, None)],
      [D(1, 8188, "Room rent deduction", "partially_valid", 8000, "",
         "The policy has no room-rent cap, so the room-rent deduction is not justified.", "room_cap", exact=False,
         cite=False)],
      15956, 7768, total=8000, total_exact=False,
      facts=["The patient stayed in hospital throughout; for a time no room was available, so the stay was billed "
             "as two admissions."],
      note="First bill (Rs 300 deduction, upheld) left out."),

    A("AB24", "mediclaim_book18#0624", OIC, "Individual Health Insurance Policy", None, 8,
      "Fracture of left knee after a fall at home; surgery", ("room @ Rs 2,800/day (entitled Rs 2,250/day)", 2800, 0),
      "unknown",
      ["[cl. 3.2] Post-hospitalisation: relevant medical expenses up to 60 days after discharge, limited to 10% of "
       "sum insured.",
       "[cl. 1.2C/1.2D] Surgeon, anaesthetist and OT charges payable at the rate for the entitled room category "
       "(Rs 2,250/day).",
       "[Non-medical] Non-medical items (attendant, MRD, ambulance etc.) are not payable."],
      [("non_medical", "Attendant, knee cap, MRD, ambulance and bills after 60 days", 10752, None),
       ("other", "Physiotherapy after discharge", 18300, None), ("ot", "OT charges", NA, None),
       ("doctor", "Assistant surgeon's fee", 6050, None),
       ("surgeon", "Surgeon, anaesthetist and OT fees (vary by room category)", NA, None),
       ("other", "Professional and investigation charges", NA, None)],
      [D(1, 10752, "Non-medical items and bills beyond 60 days", "valid", 0, "", "Correctly deducted.",
         "non_payable", cite=False),
       D(2, 18300, "Physiotherapy: no specific advice", "invalid", 18300, "cl. 3.2",
         "Physiotherapy was prescribed within the 60-day post-hospitalisation period; payable up to 10% of sum "
         "insured.", "other", exact=False),
       D(3, 500, "OT charges", "invalid", 500, "", "Related to the surgery; payable.", "other", cite=False),
       D(4, 6050, "Assistant surgeon fee", "invalid", 6050, "", "Related to the surgery; payable.", "other",
         cite=False),
       D(5, 9763, "Fees reduced proportionately (cond. 1.2C, 1.2D)", "valid", 0, "cl. 1.2C/1.2D",
         "No room exists at the entitled rate, so scaling the fees from the Rs 2,800 room is fair.", "proportionate"),
       D(6, 3102, "Restricted to hospital tariff", "valid", 0, "", "Restricted to the hospital's tariff; correct.",
         "other", cite=False)],
      None, None, total=24850, total_exact=False,
      facts=["A doctor's prescription advised physiotherapy for one month after discharge (within 60 days).",
             "The hospital's surgeon, anaesthetist and OT rates vary by room category, but it has no room at the "
             "entitled Rs 2,250/day.",
             "Professional and investigation charges were restricted to the hospital tariff."],
      note="Award header and body name different insurers; the respondent is used. Deductions sum to Rs 48,467 "
           "against the award's Rs 48,468. Claim split between cashless and reimbursement. Physiotherapy "
           "payable subject to the 10% limit (sum insured not stated)."),

    A("AB25", "individual_mediclaim_gen#0256", OIC, "Mediclaim Policy", None, 1,
      "Proliferative diabetic retinopathy with macular oedema ; intravitreal injection", NONE,
      "unknown",
      ["[cl. 3.35] Reasonable & customary (definition per the IRDAI 2013 standardisation circular, cited in the award): " + RC,
       "[cl. 4.4.23] Exclusion: treatment of age-related macular degeneration (ARMD).",
       "[cl. 4.4.21] Non-medical items are not payable."],
      [("other", "Retina treatment charges incl. instruments", NA, None),
       ("procedure", "Injection Avastin and related procedures", NA, None),
       ("surgeon", "Surgeon and OT charges", NA, None), ("consumables", "Eye drape", 142, None)],
      [D(1, 22080, "Reasonable & customary charges; instrument charges not payable (cl. 3.35, 4.4.4)", "invalid",
         22080, "cl. 3.35", "No rate evidence established what was reasonable, and the insurer cited "
         "contradictory clauses.", "reasonable_customary"),
       D(2, 4000, "ARMD treatment excluded (cl. 4.4.23)", "invalid", 4000, "cl. 4.4.23",
         "The treatment was for diabetic retinopathy, not age-related macular degeneration.", "other"),
       D(3, 1500, "Only 25% of professional charges payable (customary & reasonable)", "invalid", 1500, "cl. 3.35",
         "The charge list used was never made known to the insured; the cut is arbitrary.", "reasonable_customary"),
       D(4, 142, "Eye drape: non-medical item (cl. 4.4.21)", "valid", 0, "cl. 4.4.21",
         "Not disturbed by the Ombudsman.", "non_payable")],
      79470, 50276, total=27580,
      facts=["The diagnosis is diabetic retinopathy with macular oedema, not age-related macular degeneration.",
             "The insurer cut professional charges to 25% under an association charge list never given to the "
             "insured, and produced no comparative rate charts."],
      note="Insurer considered Rs 77,998 of the bills; Rs 1,472 not considered is outside the dispute."),

    A("AB26", "individual_mediclaim_gen#0267", NIC, "Mediclaim Policy", None, 1,
      "Right eye cataract surgery (day care)", NONE, "unknown", [NO_TERMS],
      [("other", "Cataract surgery: OT, operation and anaesthesia charges", 43225, None)],
      [D(1, 21825, "Restricted to PPN package rate (Rs 20,500)", "invalid", 21825, "",
         "The surgery was done by an independent practitioner with no PPN agreement; the package rate does not "
         "apply.", "other", cite=False)],
      43225, 20500, total=21825,
      facts=["The insurer applied the PPN package rate of a network hospital in the same premises.",
             "The treating surgeon certified he is an independent practitioner with his own registered hospital and "
             "no agreement with any insurer or TPA."],
      note="A further Rs 900 difference is not discussed in the award and is left out."),

    A("AB27", "mediclaim_book18#0304", OIC, "Mediclaim Policy", None, None, "Left-sided hemiparesis", NONE,
      "unknown", ["[cond. 4.26] Doctor's home visits during pre- and post-hospitalisation are not admissible."],
      [("other", "Hospitalisation bill", NA, None),
       ("doctor", "Doctor's home visits (pre- and post-hospitalisation)", NA, None)],
      [D(2, 43205, "Doctor's home visits in pre/post-hospitalisation not admissible (cond. 4.26)", "valid", 0,
         "cond. 4.26", "Home visits are excluded by condition 4.26.", "non_payable")],
      121789, 78584, total=0),

    A("AB28", "mediclaim_book18#0304b", OIC, "Mediclaim Policy", None, None, "Viral fever", NONE, "unknown",
      [NO_TERMS], [("other", "Hospitalisation for fever (all heads)", 17360, None)],
      [D(1, 7450, "Restricted to PPN (MOU) rates for fever management", "valid", 0, "",
         "The hospital's MOU with the TPA fixes the rates; the cut to the agreed rate stands.", "other",
         cite=False)],
      17360, 9910, total=0, note="Award states Rs 7,452 deducted; claimed minus paid is Rs 7,450.",
      facts=["The hospital has an MOU with the insurer's TPA fixing rates for fever management."]),

    A("AB29", "mediclaim_book18#0304c", UIIC, "Mediclaim Policy", None, None,
      "Tubo-ovarian mass with pus; hysterectomy", NONE, "unknown",
      ["[Policy limit] Hysterectomy: maximum 25% of the sum insured."],
      [("other", "Hysterectomy hospitalisation", 108379, None)],
      [D(1, 56751, "Hysterectomy limited to 25% of sum insured", "valid", 0, "Policy limit (hysterectomy)",
         "The policy caps hysterectomy at 25% of the sum insured.", "sublimit")],
      108379, 51625, total=0,
      note="Sum insured not stated in the award. The award states the deduction as Rs 56,751; claimed minus paid is "
           "Rs 56,754."),
]


def main():
    aw.CASES = CASES
    aw.OUT = ROOT / "data" / "awards_blind"
    aw.main()


if __name__ == "__main__":
    main()
