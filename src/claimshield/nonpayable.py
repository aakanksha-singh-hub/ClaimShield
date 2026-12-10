"""IRDAI standard lists of non-payable / subsumed items, as reproduced in Annexure-A
(Arogya Sanjeevani wordings) / Annexure-II (New India) / Annexure I (Oriental).

Item names are copied from the SBI General Arogya Sanjeevani Annexure-A (List I-IV);
only the subset used by the generator is listed here.
"""
from __future__ import annotations

# List I - items for which coverage is not available in the policy
LIST_I = [
    "BABY FOOD", "BEAUTY SERVICES", "BELTS/ BRACES", "COLD PACK/HOT PACK", "CARRY BAGS",
    "EMAIL / INTERNET CHARGES", "FOOD CHARGES OTHER THAN PATIENT's DIET PROVIDED BY HOSPITAL",
    "LAUNDRY CHARGES", "MINERAL WATER", "TELEPHONE CHARGES", "GUEST SERVICES", "CREPE BANDAGE",
    "DIAPER OF ANY TYPE", "ATTENDANT CHARGES", "CERTIFICATE CHARGES", "COURIER CHARGES",
    "MEDICAL RECORDS", "PHOTOCOPIES CHARGES", "THERMOMETER", "CERVICAL COLLAR", "SPLINT",
    "KNEE BRACES LONG/ SHORT/ HINGED", "PRIVATE NURSES CHARGES- SPECIAL NURSING CHARGES",
    "ECG ELECTRODES", "GLOVES", "NEBULISATION KIT", "KIDNEY TRAY", "MASK", "OXYGEN MASK",
    "UROMETER, URINE JUG", "AMBULANCE COLLAR", "SPACER", "STEAM INHALER",
]
# List II - subsumed into room charges
LIST_II = [
    "HAND WASH", "SHOE COVER", "CAPS", "COMB", "FOOT COVER", "GOWN", "SLIPPERS", "TISSUE PAPER",
    "TOOTH PASTE", "TOOTH BRUSH", "BED PAN", "SPUTUM CUP", "HOUSE KEEPING CHARGES",
    "AIR CONDITIONER CHARGES", "ADMISSION KIT", "DIABETIC CHART CHARGES",
    "DOCUMENTATION CHARGES / ADMINISTRATIVE EXPENSES", "DISCHARGE PROCEDURE CHARGES",
    "FILE OPENING CHARGES", "PATIENT IDENTIFICATION BAND / NAME TAG", "PULSEOXYMETER CHARGES",
]
# List III - subsumed into procedure charges
LIST_III = [
    "HAIR REMOVAL CREAM", "EYE PAD", "EYE SHEILD", "GAUZE", "WARD AND THEATRE BOOKING CHARGES",
    "MICROSCOPE COVER", "SURGICAL BLADES, HARMONICSCALPEL, SHAVER", "EYE KIT", "EYE DRAPE",
    "X-RAY FILM", "COTTON", "SURGICAL TAPE", "APRON", "TORNIQUET",
]
# List IV - subsumed into costs of treatment
LIST_IV = [
    "ADMISSION/REGISTRATION CHARGES", "URINE CONTAINER",
    "NUTRITION PLANNING CHARGES - DIETICIAN CHARGES- DIET CHARGES", "HIV KIT",
    "INFUSION PUMP- COST", "HYDROGEN PEROXIDE/SPIRIT/DISINFECTANTS ETC",
]

# Payable consumables / pharmacy items that are NOT on Lists I-IV. Insurers sometimes
# deduct these as "non-payable" (error type non_payable_misclassified).
PAYABLE_NOT_LISTED = [
    "IV CANNULA", "SYRINGES AND NEEDLES", "SUTURE MATERIAL", "URINARY CATHETER", "PPE KIT",
    "IV FLUIDS", "INFUSION SET", "SURGICAL DRAPE PACK", "BLOOD TRANSFUSION SET",
]


def classify(description: str) -> str | None:
    """Return 'I'/'II'/'III'/'IV' if the description is an item on that list, else None."""
    d = description.strip().upper()
    for name, lst in (("I", LIST_I), ("II", LIST_II), ("III", LIST_III), ("IV", LIST_IV)):
        if d in lst:
            return name
    return None
