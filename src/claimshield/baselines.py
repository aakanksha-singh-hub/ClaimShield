"""Inference backends shared by every system in the evaluation.

- mlx: local Apple-silicon inference of Qwen/Qwen3.5-4B (base) or the fine-tuned ClaimShield
  weights (LoRA adapter merged, see scripts/08_autoscientist.py). Greedy decoding, thinking off.
- adaption: a large hosted model through Adaption's chat.completions endpoint, used only as a
  reference general LLM (reported for context, not as the baseline).
Predictions are appended to results/predictions_<system>_<split>.jsonl and the run resumes
from where it stopped.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Callable

from .prompts import SYSTEM

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results"


def fewshot_messages(k: int = 3) -> list[dict]:
    """Three fixed, diverse training examples (Arogya Sanjeevani, New India, waiting period)."""
    rows = [json.loads(l) for l in (ROOT / "data" / "synthetic" / "train_sft.jsonl").open()]
    picks, seen = [], set()
    for want in (("sbig_as", "prop_on_pharmacy"), ("nia_mediclaim", "non_payable_misclassified"),
                 ("nic_as", "waiting_period_misapplied")):
        for r in rows:
            if r["policy_id"] == want[0] and want[1] in r["error_types"] and len(r["prompt"]) < 5200 and r["id"] not in seen:
                picks.append(r)
                seen.add(r["id"])
                break
    msgs = []
    for r in picks[:k]:
        msgs += [{"role": "user", "content": SYSTEM + "\n\n" + r["prompt"]},
                 {"role": "assistant", "content": r["completion"]}]
    return msgs


def mlx_generator(model_path: str, max_tokens: int = 2048) -> Callable[[list[dict]], str]:
    from mlx_lm import generate, load
    from mlx_lm.sample_utils import make_sampler
    model, tok = load(model_path)
    sampler = make_sampler(temp=0.0)

    def run(messages: list[dict]) -> str:
        try:
            prompt = tok.apply_chat_template(messages, add_generation_prompt=True, tokenize=False, enable_thinking=False)
        except TypeError:
            prompt = tok.apply_chat_template(messages, add_generation_prompt=True, tokenize=False)
        return generate(model, tok, prompt=prompt, max_tokens=max_tokens, sampler=sampler, verbose=False)
    return run


# Docs rate for qwen3.5-397b (credits per 1M tokens, docs.adaptionlabs.ai/inference-stacks/models, 9 Dec 2026)
RATE_IN, RATE_OUT = 0.55, 3.50


def adaption_generator(model: str, max_tokens: int = 2048, stage: str = "reference_llm",
                       est_prompt_tokens: int = 12000, attempts: int = 4) -> Callable[[list[dict]], str]:
    """Hosted inference with fail-closed spend control.

    - Worst case per attempt = est_prompt_tokens in + max_tokens out at the docs rate; checked against the stage cap
      and total-minus-reserve before EVERY attempt (retries included).
    - Usage is metered from the response; a missing usage field or a failed attempt is charged at the worst case.
    - The ledger (logs/credits.md) is updated after every call with the exact amount written (4 dp), so a crash loses
      at most < 0.0001 credits of accounting."""
    from .adaption_client import BudgetExceeded, check_budget, client, log_row
    c = client()
    worst = est_prompt_tokens / 1e6 * RATE_IN + max_tokens / 1e6 * RATE_OUT
    meter = {"cost": 0.0, "logged": 0.0, "calls": 0}

    def charge(cost: float, what: str):
        meter["cost"] += cost
        delta = round(meter["cost"] - meter["logged"], 4)
        if delta > 0:
            log_row(stage, what, delta, "run")
            meter["logged"] += delta

    def run(messages: list[dict]) -> str:
        for i in range(attempts):
            check_budget(stage, (meter["cost"] - meter["logged"]) + worst)  # raises BudgetExceeded -> loop stops
            try:
                r = c.chat.completions.create(model=model, messages=messages, max_tokens=max_tokens, temperature=0,
                                              reasoning_effort="none")  # thinking off, as for local models
            except BudgetExceeded:
                raise
            except Exception as e:  # noqa: BLE001 - provider may still bill a failed attempt: charge worst case
                charge(worst, f"{model}: failed attempt ({type(e).__name__}), charged worst case")
                print("  retry", type(e).__name__)
                time.sleep(10 * (i + 1))
                continue
            u = r.usage
            if u and u.prompt_tokens is not None and u.completion_tokens is not None:
                cost = u.prompt_tokens / 1e6 * RATE_IN + u.completion_tokens / 1e6 * RATE_OUT
                what = f"{model}: call {meter['calls'] + 1} ({u.prompt_tokens} in / {u.completion_tokens} out)"
            else:
                cost, what = worst, f"{model}: call {meter['calls'] + 1} (no usage reported, charged worst case)"
            meter["calls"] += 1
            charge(cost, what)
            return r.choices[0].message.content or ""
        return ""
    return run


def run_system(system: str, split: str, rows: list[dict], gen: Callable[[list[dict]], str], fewshot: int = 0,
               limit: int | None = None) -> Path:
    RESULTS.mkdir(exist_ok=True)
    out = RESULTS / f"predictions_{system}_{split}.jsonl"
    done = {json.loads(l)["case_id"] for l in out.open()} if out.exists() else set()
    shots = fewshot_messages(fewshot) if fewshot else []
    todo = [r for r in rows if r["id"] not in done][: (limit - len(done)) if limit else None]
    t0 = time.time()
    with out.open("a") as f:
        for i, r in enumerate(todo, 1):
            # same shape as the training rows: instructions + case in one user turn
            msgs = [*shots, {"role": "user", "content": SYSTEM + "\n\n" + r["prompt"]}]
            t = time.time()
            text = gen(msgs)
            f.write(json.dumps({"case_id": r["id"], "system": system, "seconds": round(time.time() - t, 1),
                                "completion": text}, ensure_ascii=False) + "\n")
            f.flush()
            if i % 10 == 0:
                print(f"  {system}/{split}: {i}/{len(todo)} ({(time.time() - t0) / i:.1f}s/case)")
    return out
