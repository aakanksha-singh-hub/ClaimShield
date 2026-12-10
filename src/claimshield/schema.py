"""Pydantic data models for ClaimShield.

Policy  - parameters extracted from a real policy wording (policies/*.yaml)
Bill    - hospital bill line items
Settlement - insurer's deduction sheet
Verdict / Audit - ground-truth (rule engine) or model output
Case    - one full example (inputs + gold audit + metadata)
"""
from __future__ import annotations

from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field

DISCLAIMER = (
    "Explainer and draft-writer, not legal or financial advice. Verify with your "
    "policy document, insurer, or the Insurance Ombudsman."
)


# --------------------------------------------------------------------------- #
# Bill categories
# --------------------------------------------------------------------------- #
class Category(str, Enum):
    room = "room"                    # room rent / boarding
    nursing = "nursing"              # nursing charges (often bundled with room)
    icu = "icu"                      # ICU / ICCU room charges
    doctor = "doctor"                # consultant visits
    surgeon = "surgeon"              # surgeon fees
    anaesthesia = "anaesthesia"
    ot = "ot"                        # operation theatre charges
    pharmacy = "pharmacy"            # drugs / medicines
    consumables = "consumables"      # medical consumables
    implants = "implants"            # implants / devices (stent, lens, plates)
    diagnostics = "diagnostics"      # lab / radiology
    ppe = "ppe"                      # PPE kits
    non_medical = "non_medical"      # admin, attendant food, toiletries...
    procedure = "procedure"          # package / procedure charges
    other = "other"


# --------------------------------------------------------------------------- #
# Policy (one YAML per real policy wording)
# --------------------------------------------------------------------------- #
class Clause(BaseModel):
    """A pointer into the public policy wording. Short excerpt only (hard rule 4)."""
    id: str                          # e.g. "cl. 3.1.1"
    excerpt: str = ""                # <= ~40 words
    page: Optional[int] = None
    confidence: Literal["verified", "uncertain"] = "verified"


class SubLimit(BaseModel):
    name: str                        # e.g. "cataract"
    applies_to: str                  # condition key, e.g. "cataract"
    cap_type: Literal["fixed", "pct_si"]
    cap_value: float                 # rupees, or fraction of SI (0.25 = 25%)
    fixed_max: Optional[float] = None  # "or Rs X whichever is lower"
    per: Literal["eye", "claim", "policy_year"] = "claim"
    clause: Clause


class WaitingPeriod(BaseModel):
    name: str                        # "initial", "specified_disease", "ped"
    days: int                        # 30, 730, 1440... (months x 30)
    months: Optional[int] = None
    applies_to: list[str] = []       # condition keys; [] = all illnesses ("ped" = declared PEDs)
    accident_exempt: bool = True
    clause: Clause


class Policy(BaseModel):
    policy_id: str                   # e.g. "sbig_arogya_sanjeevani"
    insurer: str
    product: str
    uin: str
    source_url: str
    accessed: str                    # date accessed
    # room rent
    room_cap_type: Literal["pct_si", "fixed", "none"]
    room_cap_value: float = 0.0      # 0.02 = 2% of SI per day, or rupees/day
    room_cap_max: Optional[float] = None   # absolute ceiling (e.g. Rs 5,000/day)
    room_cap_clause: Optional[Clause] = None
    icu_cap_type: Literal["pct_si", "fixed", "none"] = "none"
    icu_cap_value: float = 0.0
    icu_cap_max: Optional[float] = None
    icu_cap_clause: Optional[Clause] = None
    # proportionate deduction
    proportionate_deduction: bool = True
    prop_clause: Optional[Clause] = None
    ame_clause: Optional[Clause] = None       # definition of associate medical expenses
    db_clause: Optional[Clause] = None        # differential-billing exception
    # categories the policy wording itself defines as "associate medical expenses"
    associate_medical_expenses: list[Category] = []
    # categories the wording itself excludes from proportionate deduction
    prop_excluded: list[Category] = []
    prop_on_icu_per_wording: bool = False   # wording says ICU excess -> proportionate
    prop_needs_differential_billing: Literal["stated", "not_stated"] = "not_stated"
    # cost sharing
    copay: Optional["CopayRule"] = None
    sublimits: list[SubLimit] = []
    waiting_periods: list[WaitingPeriod] = []
    non_payable_list_ref: Optional[Clause] = None   # List I (not covered)
    subsumed_list_ref: Optional[Clause] = None      # Lists II-IV (subsumed, not separately payable)
    riders: dict[str, Clause] = {}                  # e.g. {"no_proportionate_deduction": Clause}
    regulatory_conflicts: list[str] = []            # wording vs IRDAI 2020 norms (conflict findings)
    verification_checklist: dict[str, bool] = {}
    notes: str = ""


class CopayRule(BaseModel):
    pct: Optional[float] = None      # fixed pct (0.05); None = as opted in schedule
    trigger: Literal["always", "zone_mismatch", "opted"] = "always"
    exempt_accident: bool = False
    exempt_sublimit: bool = False
    clause: Clause


Policy.model_rebuild()


# --------------------------------------------------------------------------- #
# Case inputs
# --------------------------------------------------------------------------- #
class BillLine(BaseModel):
    line_id: str                     # "B1"
    category: Category
    description: str
    amount: float
    days: Optional[int] = None       # room / ICU days


class Schedule(BaseModel):
    """Per-insured facts from the policy schedule / proposal."""
    sum_insured: float
    policy_age_days: int             # continuous coverage at admission
    declared_ped: list[str] = []     # pre-existing diseases declared & accepted
    riders: list[str] = []           # e.g. ["no_proportionate_deduction"]
    copay_opted_pct: float = 0.0     # voluntary co-pay (Oriental)
    zone_opted: Optional[str] = None # New India zone-based co-pay
    treated_zone: Optional[str] = None


class Bill(BaseModel):
    hospital: str = "City Hospital"
    admission_days: int
    diagnosis: str                   # free text
    condition_key: str               # normalised key for waiting-period lookup
    procedure: Optional[str] = None
    is_accident: bool = False
    is_ped: bool = False             # treatment relates to a declared PED
    room_type: str = "single private"
    room_rate_per_day: float = 0.0   # actual tariff of room occupied
    icu_rate_per_day: float = 0.0
    eyes_operated: int = 0           # cataract
    lines: list[BillLine]

    @property
    def total(self) -> float:
        return round(sum(l.amount for l in self.lines), 2)


class Deduction(BaseModel):
    """One row of the insurer's deduction sheet."""
    line_id: str                     # "D1"
    bill_line_id: Optional[str]      # "B4", None for whole-claim (co-pay)
    amount: float
    reason: str                      # insurer's stated reason (free text)
    reason_code: str = ""            # normalised (hidden from model)


class Settlement(BaseModel):
    claimed: float
    deductions: list[Deduction]
    paid: float


# --------------------------------------------------------------------------- #
# Audit output
# --------------------------------------------------------------------------- #
Verdict = Literal["valid", "invalid", "partially_valid", "cannot_determine"]
Basis = Literal["policy", "regulatory_note", "arithmetic", "none"]


class DeductionVerdict(BaseModel):
    line_id: str
    amount_deducted: float
    verdict: Verdict
    basis: Basis
    citation: str
    recoverable_amount: float
    explanation: str
    correct_deduction: Optional[float] = None   # gold only (not shown to model)
    error_type: Optional[str] = None            # gold only
    rupee_exact: bool = True                    # gold only: False when the source (award) does not fix the amount
    cite_scored: bool = True                    # gold only: False when the source names no clause


class Audit(BaseModel):
    deductions: list[DeductionVerdict]
    copay_on_recovered: float = 0.0  # co-pay the insurer may still apply to recovered amounts
    total_recoverable: float         # = sum(recoverable) - copay_on_recovered
    regulatory_notes: list[str] = []
    confidence: Literal["high", "medium", "low"] = "high"
    total_exact: bool = True         # gold only: False when total_recoverable is not exactly fixed by the source


class Case(BaseModel):
    case_id: str
    split: Literal["train", "val", "test", "awards"]
    policy_id: str
    language: Literal["en", "hi"] = "en"
    hospital_differential_billing: Literal["yes", "no", "unknown"]
    schedule: Schedule
    bill: Bill
    settlement: Settlement
    gold: Audit
    grievance: str = ""
    error_types: list[str] = Field(default_factory=list)
    seed: Optional[int] = None
