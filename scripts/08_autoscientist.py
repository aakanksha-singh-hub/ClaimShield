"""Step 8: AutoScientist training runs on the gated Adaptive Data training set.

  python scripts/08_autoscientist.py build              # data/adaption/final_train.jsonl (+ stats)
  python scripts/08_autoscientist.py upload [--pilot]   # raw prompt/completion dataset on Adaption
  python scripts/08_autoscientist.py launch --pilot|--main [--iterations N]
  python scripts/08_autoscientist.py wait RUN_ID        # poll, then download the best checkpoint

Model: Qwen/Qwen3.5-4B (live list_models, 2026-12-09). AutoScientist takes no free-text goal;
the goal statement (project plan, section 9) is carried by the training rows themselves (JSON schema,
exact labels) and by the Blueprint used in Adapt. autoscientist.create has no estimate mode,
so each launch is logged with credits 'unquoted' and needs the human's go-ahead.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from claimshield.adaption_client import client, log_row  # noqa: E402

D = ROOT / "data" / "adaption"
RUNS = ROOT / "logs" / "autoscientist_runs.json"
MODEL = "Qwen/Qwen3.5-4B"
GOAL = ("Given policy terms, a hospital bill and an insurer's deduction sheet, output the JSON audit exactly per "
        "schema: correct verdict and recoverable amount for every deduction, with the right clause citation, then a "
        "short grievance. Optimise for verdict accuracy and exact rupee amounts on held-out cases.")


def _runs():
    return json.loads(RUNS.read_text()) if RUNS.exists() else {}


def _save(k, v):
    r = _runs()
    r[k] = v
    RUNS.write_text(json.dumps(r, indent=1, default=str))


def build():
    orig = {json.loads(l)["id"]: json.loads(l) for l in (D / "train_upload.jsonl").open()}
    gated = {json.loads(l)["id"]: json.loads(l) for l in (D / "train_adapted_gated.jsonl").open()} \
        if (D / "train_adapted_gated.jsonl").exists() else {}
    hindi = [json.loads(l) for l in (D / "train_hi_gated.jsonl").open()] if (D / "train_hi_gated.jsonl").exists() else []
    inv = {json.loads(l)["id"]: json.loads(l)["prompt"] for l in (D / "train_invent_prompts.jsonl").open()} \
        if (D / "train_invent_prompts.jsonl").exists() else {}
    out, stats = [], {"rows": 0, "enhanced_prompt": 0, "invented_reasons": 0, "adapted_completion_text": 0, "hindi": 0}
    for cid, o in orig.items():
        g = gated.get(cid)
        use_enh = int(hashlib.md5(cid.encode()).hexdigest(), 16) % 2 == 0
        prompt = g["prompt"] if (g and use_enh) else inv.get(cid, o["prompt"])
        stats["invented_reasons"] += int(not (g and use_enh) and cid in inv)
        completion = g["completion"] if g else o["completion"]
        stats["enhanced_prompt"] += int(bool(g and use_enh and g["prompt"] != o["prompt"]))
        stats["adapted_completion_text"] += int(bool(g and g["completion"] != o["completion"]))
        out.append({"id": cid, "prompt": prompt, "completion": completion})
    for h in hindi:
        out.append({"id": h["id"] + "-hi", "prompt": h["prompt"], "completion": h["completion"]})
        stats["hindi"] += 1
    random.Random(3).shuffle(out)
    stats["rows"] = len(out)
    with (D / "final_train.jsonl").open("w") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    rng = random.Random(5)
    with (D / "final_pilot.jsonl").open("w") as f:
        for r in rng.sample(out, 1000):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    (D / "final_train_stats.json").write_text(json.dumps(stats, indent=1))
    print(stats)


def build_followup():
    """Main training set + gated award-style rows (scripts/04c_award_style.py, adapted in 06 --award)."""
    out = [json.loads(l) for l in (D / "final_train.jsonl").open()]
    orig = {json.loads(l)["id"]: json.loads(l) for l in (D / "award_upload.jsonl").open()}
    gated = {json.loads(l)["id"]: json.loads(l) for l in (D / "award_adapted_gated.jsonl").open()}
    # the adapt job ran on v1 prompts; v1 trimmed away cited clauses in 525 cases (fixed in 04c). For any case
    # whose prompt changed since v1, the rewritten prompt is discarded and the corrected original is used.
    v1 = {json.loads(l)["id"]: json.loads(l)["prompt"] for l in (D / "award_upload_v1.jsonl").open()} \
        if (D / "award_upload_v1.jsonl").exists() else {}
    n_enh = n_stale = 0
    for cid, o in orig.items():
        g = gated.get(cid)
        if g and v1 and v1.get(cid) != o["prompt"]:
            g = {**g, "prompt": o["prompt"]}
            n_stale += 1
        use_enh = int(hashlib.md5(cid.encode()).hexdigest(), 16) % 2 == 0
        prompt = g["prompt"] if (g and use_enh) else o["prompt"]
        n_enh += int(prompt != o["prompt"])
        out.append({"id": cid, "prompt": prompt, "completion": g["completion"] if g else o["completion"]})
    random.Random(4).shuffle(out)
    with (D / "final_followup.jsonl").open("w") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    stats = {"rows": len(out), "award_rows": len(orig), "award_gated": len(gated), "award_enhanced_prompt": n_enh,
             "award_stale_prompt_replaced": n_stale}
    (D / "final_followup_stats.json").write_text(json.dumps(stats, indent=1))
    print(stats)


def upload(pilot: bool, followup: bool = False):
    c = client()
    name = "final_followup" if followup else "final_pilot" if pilot else "final_train"
    r = c.datasets.upload_file(D / f"{name}.jsonl", name=f"claimshield-{name}", processing_mode="raw",
                               column_mapping={"prompt": "prompt", "completion": "completion"})
    st = c.datasets.wait_for_completion(r.dataset_id, timeout=3600)
    print(name, r.dataset_id, st.status)
    _save(f"dataset_{name}", r.dataset_id)
    rec = c.autoscientist.recommend_hyperparams(dataset_id=r.dataset_id, model=MODEL)
    _save(f"recommended_{name}", rec.model_dump())
    print("recommended:", rec.model_dump())


def launch(pilot: bool, iterations: int | None, followup: bool = False):
    c = client()
    key = "dataset_final_followup" if followup else "dataset_final_pilot" if pilot else "dataset_final_train"
    did = _runs()[key]
    kw = dict(dataset_id=did, model=MODEL, max_iterations=iterations or (1 if pilot else 3))
    if not pilot:
        # pilot (recommended lr 5e-5, 1 epoch = 21 steps) ended with loss still falling 0.72 -> 0.41: train longer
        kw["hyperparams"] = {"training_type": "lora", "n_epochs": 3, "learning_rate": 2e-4}
    run = c.autoscientist.create(**kw)
    d = run.model_dump()
    stage = "autoscientist_followup" if followup else "autoscientist_pilot" if pilot else "autoscientist_main"
    log_row(stage, f"autoscientist {MODEL} iters={kw['max_iterations']} hp={kw.get('hyperparams')} on {key}", 0.0, "run (unquoted; see dashboard)", d["id"])
    _save(f"run_{'followup' if followup else 'pilot' if pilot else 'main'}", d)
    print(json.dumps(d, indent=1, default=str))


def wait(run_id: str):
    c = client()
    run = c.autoscientist.wait_for_completion(run_id, timeout=12 * 3600)
    d = run.model_dump()
    _save(f"final_{run_id}", d)
    print(json.dumps(d, indent=1, default=str))
    if d["status"] != "succeeded" or not d.get("download_available"):
        raise SystemExit(f"run {d['status']}: {d.get('error')}")
    ck = ROOT / "checkpoints" / run_id
    ck.mkdir(parents=True, exist_ok=True)
    tgz = ck / "best-checkpoint.tgz"
    with c.autoscientist.with_streaming_response.download(run_id) as resp:
        resp.stream_to_file(tgz)
    (ck / "adapter").mkdir(exist_ok=True)
    # the archive is zstd-compressed despite the .tgz name (verified on the pilot)
    subprocess.run(["tar", "--zstd", "-xf", str(tgz), "-C", str(ck / "adapter")], check=True)
    print("extracted to", ck / "adapter", sorted(p.name for p in (ck / "adapter").rglob("*"))[:20])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "upload", "launch", "wait"])
    ap.add_argument("run_id", nargs="?")
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--main", action="store_true")
    ap.add_argument("--followup", action="store_true")
    ap.add_argument("--iterations", type=int)
    a = ap.parse_args()
    {"build": build_followup if a.followup else build, "upload": lambda: upload(a.pilot, a.followup),
     "launch": lambda: launch(a.pilot, a.iterations, a.followup),
     "wait": lambda: wait(a.run_id)}[a.cmd]()


if __name__ == "__main__":
    main()
