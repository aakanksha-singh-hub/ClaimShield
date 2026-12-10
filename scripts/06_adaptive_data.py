"""Step 6: Adaptive Data (Blueprint + Adapt, Translate to Hindi, Invent) with a label-preservation gate.

Subcommands (run in order; each billable call is estimated + logged first, see adaption_client.guarded):
  prep                 write data/adaption/*.jsonl upload files (no API calls)
  estimate             quote every stage, spend nothing
  adapt --pilot        Adapt 300 train rows with the Blueprint -> download -> gate -> report
  adapt --main         Adapt the full train split
  hindi                Translate the grievance text of 25% of train cases to Hindi (JSON stays English)
  hindi_collect        download translation, gate (same rupee figures, Devanagari, <=200 words) -> train_hi_gated
  test_hi              Hindi slice of the synthetic test set (100 cases; grievance requested in Hindi; no API)
  invent               Invent a dataset of insurer deduction-reason phrasings (wording variety only)
  quality              print quality grade before/after for every dataset id in logs/adaption_datasets.json
"""
from __future__ import annotations

import argparse
import io
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from claimshield.adaption_client import client, guarded  # noqa: E402
from claimshield.gate import completion_ok, prompt_ok, repair  # noqa: E402

D = ROOT / "data" / "adaption"
IDS = ROOT / "logs" / "adaption_datasets.json"

BLUEPRINT = (
    "You are ClaimShield, an auditor of Indian health-insurance claim settlements. Always output the JSON audit "
    "first, exactly in the given schema, then 'GRIEVANCE:' and a draft letter of at most 150 words. Never change "
    "any number, line id, verdict, basis or clause id in the JSON: they are computed by a rule engine. Cite policy "
    "clause ids; IRDAI 2020 norms are regulatory notes only (status unverified-current). Say cannot_determine "
    "when information is missing. Use polite, plain language; Hindi output uses simple everyday Hindi. Never give "
    "legal or financial advice: this is an explainer and draft-writer; the user should verify with the policy "
    "document, the insurer or the Insurance Ombudsman."
)
INVENT_PROMPT = (
    "Each row is one line from a deduction sheet or settlement letter written by an Indian health insurer or TPA "
    "for a partially settled hospitalisation claim. The prompt names the deduction category (one of: room rent "
    "above eligibility, proportionate deduction, non-payable item, co-payment, sub-limit capping, waiting period) "
    "and the completion is a realistic, terse reason text as insurers actually write it, in Indian English, "
    "sometimes with abbreviations (e.g. 'Prop. ded.', 'NME', 'as per T&C'). No names, no policy numbers."
)


def save_ids(key, val):
    d = json.loads(IDS.read_text()) if IDS.exists() else {}
    d[key] = val
    IDS.write_text(json.dumps(d, indent=1))


def rows(split):
    out = []
    for l in (ROOT / "data" / "synthetic" / f"{split}_sft.jsonl").open():
        r = json.loads(l)
        out.append({"id": r["id"], "prompt": r["system"] + "\n\n" + r["prompt"], "completion": r["completion"]})
    return out


def prep():
    D.mkdir(parents=True, exist_ok=True)
    tr = rows("train")
    rng = random.Random(7)
    pilot = rng.sample(tr, 300)
    for name, rs in (("pilot", pilot), ("train", tr)):
        with (D / f"{name}_upload.jsonl").open("w") as f:
            for r in rs:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    te = rows("test")
    hi = random.Random(11).sample(te, 100)
    with (D / "test_hi_upload.jsonl").open("w") as f:
        for r in hi:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"pilot={len(pilot)} train={len(tr)} test_hi={len(hi)} -> {D}")


def upload(c, name):
    r = c.datasets.upload_file(D / f"{name}_upload.jsonl", name=f"claimshield-{name}")
    did = r.dataset_id
    c.datasets.wait_for_completion(did, timeout=1800)
    save_ids(f"{name}_upload", did)
    return did


def adapt_kwargs(n):
    return dict(column_mapping={"prompt": "prompt", "completion": "completion"},
                recipe_specification={"recipes": {"prompt_rephrase": True, "deduplication": False,
                                                  "reasoning_traces": False}},
                brand_controls={"blueprint": BLUEPRINT, "length": "concise"},
                job_specification={"max_rows": n})


def download_jsonl(c, did) -> list[dict]:
    raw = c.datasets.download(did, file_format="jsonl")
    data = raw.read() if hasattr(raw, "read") else raw.content
    return [json.loads(l) for l in io.StringIO(data.decode("utf-8")) if l.strip()]


def match_id(row: dict) -> str | None:
    import re
    for v in row.values():
        if isinstance(v, str):
            m = re.search(r"CS-((?:train|val|test)-\d{5})", v)
            if m:
                return m.group(1)
    return None


def gate_rows(orig: list[dict], new: list[dict], tag: str) -> list[dict]:
    by = {r["id"]: r for r in orig}
    stats = {"returned": len(new), "matched": 0, "prompt_kept_new": 0, "completion_kept_new": 0, "reasons": {}}
    out = []
    for n in new:
        cid = n.get("id") or match_id(n)
        o = by.get(cid)
        if not o:
            continue
        stats["matched"] += 1
        # Adaption returns originals in prompt/completion and rewrites in enhanced_* (verified on the pilot)
        np_ = n.get("enhanced_prompt") or n.get("prompt", "")
        nc = n.get("enhanced_completion") or n.get("completion", "")
        pok, pr = prompt_ok(o["prompt"], np_)
        cok, cr = completion_ok(o["completion"], nc)
        for k in (pr, cr):
            stats["reasons"][k] = stats["reasons"].get(k, 0) + 1
        stats["prompt_kept_new"] += pok
        stats["completion_kept_new"] += cok
        fixed, rs = repair(o["prompt"], o["completion"], nc)
        for k2, v2 in rs.items():
            stats[k2] = stats.get(k2, 0) + v2
        out.append({"id": cid, "prompt": np_ if pok else o["prompt"], "completion": fixed,
                    "source": f"{tag}:{'P' if pok else 'p'}{'C' if cok else 'c'}"})
    stats["prompt_accept_rate"] = round(stats["prompt_kept_new"] / max(1, stats["matched"]), 3)
    stats["completion_accept_rate"] = round(stats["completion_kept_new"] / max(1, stats["matched"]), 3)
    (D / f"gate_{tag}.json").write_text(json.dumps(stats, indent=1))
    print(json.dumps(stats, indent=1))
    return out


def prep_award():
    """Follow-up run: award-style cases from scripts/04c_award_style.py."""
    rs = rows("train_award")
    with (D / "award_upload.jsonl").open("w") as f:
        for r in rs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"award={len(rs)} -> {D / 'award_upload.jsonl'}")


def adapt(pilot: bool, dry: bool, award: bool = False):
    c = client()
    name = "award" if award else "pilot" if pilot else "train"
    n = sum(1 for _ in (D / f"{name}_upload.jsonl").open())
    did = upload(c, name)
    stage = "adapt_followup" if award else "adapt_pilot" if pilot else "adapt_main"
    resp = guarded(stage, f"adapt {name} {n} rows", lambda **kw: c.datasets.adapt(did, **kw), dry_run=dry,
                   **adapt_kwargs(n))
    if dry:
        return
    out_id = (resp.dataset_id if getattr(resp, "dataset_id", None) else did)
    save_ids(f"{name}_adapted", out_id)
    st = c.datasets.wait_for_completion(out_id, timeout=4 * 3600)
    print("status", st.status)
    ev = c.datasets.wait_for_evaluation(out_id, timeout=3600)
    (D / f"quality_{name}.json").write_text(json.dumps(ev.model_dump(), indent=1, default=str))
    new = download_jsonl(c, out_id)
    (D / f"{name}_adapted_raw.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in new))
    kept = gate_rows([json.loads(l) for l in (D / f"{name}_upload.jsonl").open()], new, f"adapt_{name}")
    with (D / f"{name}_adapted_gated.jsonl").open("w") as f:
        for r in kept:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


HI_SEED, HI_SHARE = 13, 0.25
DEVANAGARI = re.compile(r"[\u0900-\u097F]")
TAG = re.compile(r"\[?CS-((?:train|val|test)-\d{5})\]?")


def _hi_digits(s: str) -> str:
    return s.translate(str.maketrans("\u0966\u0967\u0968\u0969\u096a\u096b\u096c\u096d\u096e\u096f", "0123456789"))


def hindi_ok(english: str, hindi: str) -> tuple[bool, str]:
    """Label-safety gate for a translated grievance: same rupee figures, mostly Devanagari, short."""
    if not hindi or len(DEVANAGARI.findall(hindi)) < 0.5 * len(re.sub(r"[\W\d_]", "", hindi)):
        return False, "not_hindi"
    nums = lambda t: sorted(re.sub(",", "", x) for x in re.findall(r"\d[\d,]*\d|\d", _hi_digits(t)))
    if nums(english) != nums(hindi):
        return False, "numbers_changed"
    if len(hindi.split()) > 200:
        return False, "too_long"
    return True, "ok"


def hindi_prep() -> list[dict]:
    """Translation source: only the grievance text of 25% of train cases (JSON audit stays English: exact labels)."""
    from claimshield.prompts import grievance
    from claimshield.schema import Case
    cases = [Case.model_validate_json(l) for l in (ROOT / "data/synthetic/train.jsonl").open()]
    pick = random.Random(HI_SEED).sample(cases, round(HI_SHARE * len(cases)))
    rows = []
    for c in pick:
        g = c.grievance or grievance(c)
        rows.append({"id": c.case_id, "prompt": f"[CS-{c.case_id}]\n{g}", "completion": f"[CS-{c.case_id}]\n{g}"})
    with (D / "hi_src_upload.jsonl").open("w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return rows


def hindi(dry: bool):
    c = client()
    rows = hindi_prep()
    did = json.loads(IDS.read_text()).get("hi_src_upload") if IDS.exists() else None
    if not did:
        r = c.datasets.upload_file(D / "hi_src_upload.jsonl", name="claimshield-hi-src", processing_mode="raw",
                                   column_mapping={"prompt": "prompt", "completion": "completion"})
        c.datasets.wait_for_completion(r.dataset_id, timeout=1800)
        did = r.dataset_id
        save_ids("hi_src_upload", did)
    resp = guarded("translate_hindi", f"translate {len(rows)} grievances -> hi",
                   lambda **kw: c.datasets.translate(did, **kw), dry_run=dry, sample_rate=1.0, languages=["hi"])
    if not dry:
        tid = getattr(resp, "dataset_id", None) or getattr(resp, "id", None)
        save_ids("hi_translated", tid)
        print("translation launched", tid)


def hindi_collect():
    """Download the translation, gate each grievance, write train_hi_gated.jsonl + the test_hi split."""
    from claimshield.prompts import gold_json, grievance, render_input
    from claimshield.schema import Case
    c = client()
    tid = json.loads(IDS.read_text())["hi_translated"]
    st = c.datasets.wait_for_completion(tid, timeout=5400)
    print("translate status", getattr(st, "status", st))
    got = download_jsonl(c, tid)
    (D / "hi_translated_raw.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in got) + "\n")
    cases = {c_.case_id: c_ for c_ in (Case.model_validate_json(l) for l in (ROOT / "data/synthetic/train.jsonl").open())}
    stats, kept = {"returned": len(got), "hindi_rows": 0, "reasons": {}}, {}
    for r in got:
        for col in ("enhanced_completion", "original_completion", "completion", "enhanced_prompt", "original_prompt", "prompt"):
            t = r.get(col)
            if isinstance(t, str) and DEVANAGARI.search(t):
                break
        else:
            continue
        m = TAG.search(t) or TAG.search(json.dumps(r, ensure_ascii=False))
        if not m or m.group(1) not in cases or m.group(1) in kept:
            continue
        stats["hindi_rows"] += 1
        case = cases[m.group(1)]
        en = case.grievance or grievance(case)
        hi = TAG.sub("", t).strip()
        ok, why = hindi_ok(en, hi)
        stats["reasons"][why] = stats["reasons"].get(why, 0) + 1
        if ok:
            kept[case.case_id] = (case, hi)
    from claimshield.prompts import SYSTEM
    with (D / "train_hi_gated.jsonl").open("w") as f:
        for cid, (case, hi) in kept.items():
            case = case.model_copy(update={"language": "hi"})
            f.write(json.dumps({"id": cid, "prompt": SYSTEM + "\n\n" + render_input(case),
                                "completion": json.dumps(gold_json(case.gold), ensure_ascii=False)
                                + "\n\nGRIEVANCE:\n" + hi}, ensure_ascii=False) + "\n")
    stats["kept"] = len(kept)
    (D / "gate_hindi.json").write_text(json.dumps(stats, indent=1))
    print(json.dumps(stats, indent=1))


def test_hi():
    """Hindi slice of the synthetic test set: same cases and gold JSON, grievance requested in Hindi (no API)."""
    from claimshield.prompts import SYSTEM, render_input, render_output
    from claimshield.schema import Case
    ids = [json.loads(l)["id"] for l in (D / "test_hi_upload.jsonl").open()]
    cases = {c_.case_id: c_ for c_ in (Case.model_validate_json(l) for l in (ROOT / "data/synthetic/test.jsonl").open())}
    out = ROOT / "data" / "synthetic"
    with (out / "test_hi.jsonl").open("w") as fc, (out / "test_hi_sft.jsonl").open("w") as fs:
        for i in ids:
            c_ = cases[i].model_copy(update={"language": "hi"})
            fc.write(c_.model_dump_json() + "\n")
            fs.write(json.dumps({"id": i, "policy_id": c_.policy_id, "language": "hi", "error_types": c_.error_types,
                                 "system": SYSTEM, "prompt": render_input(c_), "completion": render_output(c_)},
                                ensure_ascii=False) + "\n")
    print("test_hi", len(ids))


def apply_invent():
    """Put curated invented reason phrasings into 50% of test cases (test pool) and 30% of train cases (train pool).
    Idempotent: always starts from the pre-invent copies."""
    import shutil
    from claimshield.phrasings import chosen, load_pool, substitute
    from claimshield.prompts import SYSTEM, render_input, render_output
    from claimshield.schema import Case
    pool = load_pool(D / "invented_reasons.json")
    syn = ROOT / "data" / "synthetic"
    stats = {}
    for split, frac, share in (("test", 0.5, 0.7), ("train", 0.3, 0.7)):
        pre = syn / f"{split}_preinvent.jsonl"
        if not pre.exists():
            shutil.copy(syn / f"{split}.jsonl", pre)
        cases = [Case.model_validate_json(l) for l in pre.open()]
        n_cases = n_ded = 0
        if split == "test":
            with (syn / "test.jsonl").open("w") as fc, (syn / "test_sft.jsonl").open("w") as fs:
                for c_ in cases:
                    if chosen(c_.case_id, frac):
                        c_, n = substitute(c_, pool, "test", share)
                        n_cases += n > 0
                        n_ded += n
                    fc.write(c_.model_dump_json() + "\n")
                    fs.write(json.dumps({"id": c_.case_id, "policy_id": c_.policy_id, "language": c_.language,
                                         "error_types": c_.error_types, "system": SYSTEM, "prompt": render_input(c_),
                                         "completion": render_output(c_)}, ensure_ascii=False) + "\n")
        else:
            with (D / "train_invent_prompts.jsonl").open("w") as f:
                for c_ in cases:
                    if not chosen(c_.case_id, frac):
                        continue
                    c2, n = substitute(c_, pool, "train", share)
                    if n:
                        n_cases += 1
                        n_ded += n
                        f.write(json.dumps({"id": c_.case_id, "prompt": SYSTEM + "\n\n" + render_input(c2)},
                                           ensure_ascii=False) + "\n")
        stats[split] = {"cases_changed": n_cases, "deductions_rephrased": n_ded}
    test_hi()
    (D / "invent_applied.json").write_text(json.dumps(stats, indent=1))
    print(stats)


def invent(dry: bool):
    c = client()
    resp = guarded("invent_reason_phrases", "invent 200 reason phrasings",
                   lambda **kw: c.datasets.invent(**kw), dry_run=dry, rows=200,
                   name="claimshield-deduction-reason-phrasings", dataset_prompt=INVENT_PROMPT)
    if not dry:
        save_ids("invent_reasons", resp.id)


def quality():
    c = client()
    for k, did in json.loads(IDS.read_text()).items():
        try:
            e = c.datasets.get_evaluation(did)
            q = e.quality.model_dump() if e.quality else None
            print(k, did, e.status, q)
        except Exception as ex:  # noqa: BLE001
            print(k, did, "n/a", type(ex).__name__)


def regate(name: str):
    """Re-run the gate on an already downloaded file (no API calls)."""
    new = [json.loads(l) for l in (D / f"{name}_adapted_raw.jsonl").open() if l.strip()]
    kept = gate_rows([json.loads(l) for l in (D / f"{name}_upload.jsonl").open()], new, f"adapt_{name}")
    with (D / f"{name}_adapted_gated.jsonl").open("w") as f:
        for r in kept:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["prep", "prep_award", "estimate", "adapt", "hindi", "hindi_collect", "test_hi", "invent", "apply_invent", "quality",
                                       "regate"])
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--main", action="store_true")
    ap.add_argument("--award", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.cmd == "prep":
        prep()
    elif a.cmd == "prep_award":
        prep_award()
    elif a.cmd == "estimate":
        invent(True)
        adapt(True, True)
    elif a.cmd == "adapt":
        adapt(a.pilot, a.dry_run, a.award)
    elif a.cmd == "hindi":
        hindi(a.dry_run)
    elif a.cmd == "hindi_collect":
        hindi_collect()
    elif a.cmd == "test_hi":
        test_hi()
    elif a.cmd == "apply_invent":
        apply_invent()
    elif a.cmd == "invent":
        invent(a.dry_run)
    elif a.cmd == "quality":
        quality()
    elif a.cmd == "regate":
        regate("pilot" if a.pilot else "train")


if __name__ == "__main__":
    main()
