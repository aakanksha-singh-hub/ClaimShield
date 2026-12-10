"""Thin wrapper over the official Adaption SDK (pip `adaption`, verified against v0.21.0
method signatures and docs.adaptionlabs.ai/api/python on 2026-12-09).

Every billable call goes through `guarded()`: it first calls the same method with
estimate=True, appends the quote to logs/credits.md, refuses if the stage cap or the
overall budget (configs/budget.yaml) would be exceeded, and only then runs the job.
The API key is read from .env (ADAPTION_API_KEY) and never printed.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
from pathlib import Path
from typing import Any, Callable

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
LOG = ROOT / "logs" / "credits.md"
RUNS = ROOT / "logs" / "adaption_runs.jsonl"


class BudgetExceeded(RuntimeError):
    pass


def client():
    load_dotenv(ROOT / ".env")
    if not os.environ.get("ADAPTION_API_KEY"):
        raise RuntimeError("ADAPTION_API_KEY missing: add it to .env (never paste it in chat).")
    from adaption import Adaption
    return Adaption(max_retries=3, timeout=120)


def _budget():
    return yaml.safe_load((ROOT / "configs" / "budget.yaml").read_text())


def spent() -> dict[str, float]:
    """Sum of credits per stage from logs/credits.md (rows with status 'run')."""
    out: dict[str, float] = {}
    if not LOG.exists():
        return out
    for line in LOG.read_text().splitlines():
        m = re.match(r"\|\s*[^|]+\|\s*([\w_]+)\s*\|[^|]*\|\s*([\d.]+)\s*\|\s*run\s*\|", line)
        if m:
            out[m.group(1)] = out.get(m.group(1), 0.0) + float(m.group(2))
    return out


def log_row(stage: str, what: str, credits: float, status: str, ref: str = ""):
    LOG.parent.mkdir(exist_ok=True)
    if not LOG.exists():
        LOG.write_text("# Adaption credit log\n\nBudget: configs/budget.yaml. 'estimate' rows are quotes; "
                       "'run' rows are spent.\n\n| time (IST) | stage | job | credits | status | ref |\n"
                       "|---|---|---|---|---|---|\n")
    ist = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d %H:%M")
    with LOG.open("a") as f:
        f.write(f"| {ist} | {stage} | {what} | {credits:.4f} | {status} | {ref} |\n")


def _quote(resp: Any) -> float:
    d = resp.model_dump() if hasattr(resp, "model_dump") else dict(resp)
    for k in ("estimated_credits_consumed", "estimatedCreditsConsumed", "estimated_credits", "credits", "cost"):
        if d.get(k) is not None:
            return float(d[k])
    raise ValueError(f"no credit estimate in response keys {sorted(d)}")


def guarded(stage: str, what: str, call: Callable[..., Any], *, dry_run: bool = False, **kwargs) -> Any:
    """Estimate -> log -> budget check -> run. `call` must accept estimate=bool."""
    b = _budget()
    q = _quote(call(estimate=True, **kwargs))
    log_row(stage, what, q, "estimate")
    s = spent()
    stage_cap = b["stages"].get(stage, 0)
    total_after = sum(s.values()) + q
    if s.get(stage, 0) + q > stage_cap:
        raise BudgetExceeded(f"{stage}: {s.get(stage, 0):.1f} spent + {q:.1f} > stage cap {stage_cap}")
    if total_after > b["total_credits"] - b["reserve"]:
        raise BudgetExceeded(f"total {total_after:.1f} would exceed {b['total_credits']} - reserve {b['reserve']}")
    if dry_run:
        print(f"[dry-run] {stage}/{what}: quote {q:.2f} credits (stage {s.get(stage, 0):.1f}/{stage_cap})")
        return None
    resp = call(**kwargs)
    d = resp.model_dump() if hasattr(resp, "model_dump") else {}
    ref = d.get("dataset_id") or d.get("id") or d.get("run_id") or ""
    log_row(stage, what, q, "run", str(ref))
    with RUNS.open("a") as f:
        f.write(json.dumps({"stage": stage, "what": what, "quote": q, "response": d}, default=str) + "\n")
    return resp


def check_budget(stage: str, credits: float) -> None:
    """Pre-flight check for spend that has no estimate endpoint (hosted inference). Raises BudgetExceeded."""
    b = _budget()
    s = spent()
    if s.get(stage, 0) + credits > b["stages"].get(stage, 0):
        raise BudgetExceeded(f"{stage}: {s.get(stage, 0):.2f} spent + {credits:.2f} > stage cap {b['stages'].get(stage, 0)}")
    if sum(s.values()) + credits > b["total_credits"] - b["reserve"]:
        raise BudgetExceeded("total would exceed budget minus reserve")
