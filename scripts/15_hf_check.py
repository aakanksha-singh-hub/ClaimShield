"""Check the released Hugging Face copy of the model (checkpoints/<run>/merged), loaded with plain transformers the way
the model card, Kaggle notebook and demo Space load it, against the answers recorded by the MLX evaluation.

Run only when no MLX eval is running (memory). Usage: python scripts/15_hf_check.py [--n 4]
Writes results/hf_load_check.json.
"""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

import torch
import yaml
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]


def parse(text):
    m = re.search(r"\{.*\}", (text or "").split("GRIEVANCE:")[0], re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except json.JSONDecodeError:
        return None


def key(j):
    if not j or not isinstance(j.get("deductions"), list):
        return None
    return {d.get("line_id"): (d.get("verdict"), round(float(d.get("recoverable_amount") or 0))) for d in j["deductions"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=4)
    a = ap.parse_args()
    rcfg = yaml.safe_load((ROOT / "configs/release.yaml").read_text())
    path = ROOT / "checkpoints" / rcfg["runs"][rcfg["release_system"]] / "merged"
    ex = json.loads((ROOT / "space/examples.json").read_text())
    real = [e for e in ex if e["label"].startswith("Real")]
    syn = [e for e in ex if not e["label"].startswith("Real")]
    pick = (real[: (a.n + 1) // 2] + syn[: a.n // 2])[: a.n]

    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    t0 = time.time()
    tok = AutoTokenizer.from_pretrained(path)
    model = AutoModelForCausalLM.from_pretrained(path, dtype=torch.bfloat16).to(dev).eval()
    load_s = round(time.time() - t0, 1)
    print(f"loaded {type(model).__name__} on {dev} in {load_s}s", flush=True)

    rows = []
    for e in pick:
        msgs = [{"role": "system", "content": e["system"]}, {"role": "user", "content": e["prompt"]}]
        text = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
        ids = tok(text, return_tensors="pt").to(dev)
        t = time.time()
        with torch.no_grad():
            out = model.generate(**ids, max_new_tokens=2048, do_sample=False)
        comp = tok.decode(out[0, ids["input_ids"].shape[1]:], skip_special_tokens=True)
        hf, mlx = key(parse(comp)), key(parse(e["recorded"]))
        same = hf is not None and hf == mlx
        lines = len(mlx or {})
        agree = sum(1 for k, v in (mlx or {}).items() if (hf or {}).get(k) == v)
        rows.append({"label": e["label"], "seconds": round(time.time() - t, 1), "json_valid": hf is not None,
                     "has_grievance": "GRIEVANCE:" in comp, "lines_agree": f"{agree}/{lines}",
                     "identical_audit": same, "completion": comp})
        print(f"{e['label'][:60]}: json={hf is not None} agree={agree}/{lines} {rows[-1]['seconds']}s", flush=True)

    res = {"model_path": str(path.relative_to(ROOT)), "class": type(model).__name__, "device": dev,
           "transformers": __import__("transformers").__version__, "torch": torch.__version__,
           "load_seconds": load_s, "cases": rows,
           "all_json_valid": all(r["json_valid"] for r in rows),
           "all_lines_agree": all(r["lines_agree"].split("/")[0] == r["lines_agree"].split("/")[1] for r in rows)}
    (ROOT / "results/hf_load_check.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    print(json.dumps({k: v for k, v in res.items() if k != "cases"}, indent=1))


if __name__ == "__main__":
    main()
