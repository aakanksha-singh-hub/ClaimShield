"""ClaimShield demo: audit each deduction on an Indian health-insurance settlement.

Recorded answers (instant) come from the released model's evaluation run. "Run live" loads the model with
transformers and needs a GPU Space (ZeroGPU or a paid GPU); on CPU it is very slow.
"""
from __future__ import annotations

import html
import json
import os
import re
from pathlib import Path

import gradio as gr

MODEL_ID = os.environ.get("CLAIMSHIELD_MODEL", "CLAIMSHIELD_MODEL_ID")  # set in the Space settings at release
DISCLAIMER = ("Explainer and draft-writer, not legal or financial advice. Verify with your policy document, insurer, "
              "or the Insurance Ombudsman.")
EX = json.loads((Path(__file__).parent / "examples.json").read_text())
BY_LABEL = {e["label"]: e for e in EX}
DEFAULT = next((e["label"] for e in EX if " AB09:" in e["label"]), EX[0]["label"])  # opens on a real award

try:  # ZeroGPU on Hugging Face; a no-op decorator elsewhere
    import spaces
    gpu = spaces.GPU(duration=120)
except Exception:  # noqa: BLE001
    def gpu(f):
        return f

_model = _tok = None


def _load():
    global _model, _tok
    if _model is None:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        _tok = AutoTokenizer.from_pretrained(MODEL_ID)
        accel = torch.cuda.is_available() or torch.backends.mps.is_available()
        _model = AutoModelForCausalLM.from_pretrained(
            MODEL_ID, dtype=torch.bfloat16 if accel else torch.float32, device_map="auto")
    return _model, _tok


@gpu
def generate(system: str, prompt: str) -> str:
    import torch
    model, tok = _load()
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": prompt}]
    text = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    ids = tok(text, return_tensors="pt").to(model.device)
    with torch.no_grad():
        out = model.generate(**ids, max_new_tokens=2048, do_sample=False)
    return tok.decode(out[0, ids["input_ids"].shape[1]:], skip_special_tokens=True)


def parse(text: str):
    m = re.search(r"\{.*\}", (text or "").split("GRIEVANCE:")[0], re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except json.JSONDecodeError:
        return None


def rs(x):
    try:
        return f"Rs {float(x):,.0f}"
    except (TypeError, ValueError):
        return "-"


VERDICT_COLOUR = {"valid": "#2e7d32", "invalid": "#c62828", "partially_valid": "#ef6c00", "cannot_determine": "#6d6d6d"}


def audit_html(completion: str, ex: dict | None) -> str:
    j = parse(completion)
    if not j or not isinstance(j.get("deductions"), list):
        return "<p><b>No valid JSON audit in the answer.</b></p>"
    gold = {g["line_id"]: g for g in (ex or {}).get("gold", [])}
    head = "<tr><th>Line</th><th>Deducted</th><th>ClaimShield</th><th>Recoverable</th><th>Clause</th>"
    head += f"<th>{html.escape(ex['gold_source'])}</th>" if gold else ""
    rows = []
    for d in j["deductions"]:
        v = str(d.get("verdict", ""))
        g = gold.get(d.get("line_id"))
        cell = ""
        if g:
            ok = g["verdict"] == v and abs(float(g["recoverable_amount"] or 0) - float(d.get("recoverable_amount") or 0)) <= 1
            cell = (f"<td>{'✅' if ok else '❌'} {html.escape(g['verdict'])}, {rs(g['recoverable_amount'])}</td>")
        rows.append(
            f"<tr><td>{html.escape(str(d.get('line_id', '')))}</td><td>{rs(d.get('amount_deducted'))}</td>"
            f"<td style='color:{VERDICT_COLOUR.get(v, '#000')};font-weight:600'>{html.escape(v)}</td>"
            f"<td>{rs(d.get('recoverable_amount'))}</td><td>{html.escape(str(d.get('citation', '')))}</td>{cell}</tr>"
            f"<tr><td></td><td colspan='{5 if gold else 4}' style='font-size:0.9em;color:#444'>"
            f"{html.escape(str(d.get('explanation', '')))}</td></tr>")
    total = f"<p><b>Total recoverable (ClaimShield): {rs(j.get('total_recoverable'))}</b>"
    if ex:
        total += f" &nbsp;·&nbsp; {html.escape(ex['gold_source'])}: {rs(ex['gold_total'])}"
    total += "</p>"
    notes = j.get("regulatory_notes") or []
    notes_html = ("<p><b>Regulatory notes</b> (status: unverified-current):<br>" +
                  "<br>".join(html.escape(str(n)) for n in notes) + "</p>") if notes else ""
    return f"<table>{head}</tr>{''.join(rows)}</table>{total}{notes_html}"


def grievance(completion: str) -> str:
    parts = (completion or "").split("GRIEVANCE:", 1)
    return parts[1].strip() if len(parts) == 2 else ""


def show_example(label):
    ex = BY_LABEL[label]
    return ex["prompt"], audit_html(ex["recorded"], ex), grievance(ex["recorded"]), ex["recorded"]


def run_live(label, prompt):
    ex = BY_LABEL.get(label)
    system = (ex or EX[0])["system"]
    try:
        out = generate(system, prompt)
    except Exception as e:  # noqa: BLE001
        msg = f"Live run failed: {type(e).__name__}: {e}. Recorded answers above still work."
        return f"<p><b>{html.escape(msg)}</b></p>", "", ""
    same = ex if ex and prompt.strip() == ex["prompt"].strip() else None  # gold only for the unedited case
    return audit_html(out, same), grievance(out), out


with gr.Blocks(title="ClaimShield") as demo:
    gr.Markdown(f"""# ClaimShield
A 4B open model (Qwen3.5-4B fine-tuned with **AutoScientist by Adaption** on data built with **Adaptive Data by
Adaption**) that audits each deduction on an Indian health-insurance settlement: valid or not, the policy clause, the
rupees recoverable, and a short grievance letter.

> **{DISCLAIMER}**

Pick a case to see the model's recorded answer next to the gold answer. Real awards are much harder than synthetic
cases: many turn on "reasonable and customary" judgments that no policy clause settles, and the model is often wrong
on them. You can edit the case text and run the model live (needs a GPU).""")
    pick = gr.Dropdown(choices=list(BY_LABEL), value=DEFAULT, label="Case")
    with gr.Row():
        with gr.Column(scale=5):
            prompt = gr.Textbox(label="Case (policy terms, bill, insurer's deduction sheet) - editable", lines=28)
        with gr.Column(scale=6):
            audit = gr.HTML(label="Audit")
            letter = gr.Textbox(label="Draft grievance letter", lines=8)
            with gr.Accordion("Raw model output", open=False):
                raw = gr.Textbox(lines=10, show_label=False)
    live = gr.Button("Run the model live on this text", variant="primary")
    gr.Markdown("Every number on this page comes from the model's output or the released test sets. Full results, "
                "per-row predictions and the scorer are in the model and dataset repositories.")
    pick.change(show_example, pick, [prompt, audit, letter, raw])
    demo.load(show_example, pick, [prompt, audit, letter, raw])
    live.click(run_live, [pick, prompt], [audit, letter, raw])

if __name__ == "__main__":
    demo.launch()
