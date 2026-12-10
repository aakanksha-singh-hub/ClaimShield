---
title: ClaimShield
emoji: 🧾
colorFrom: red
colorTo: gray
sdk: gradio
app_file: app.py
pinned: false
license: apache-2.0
short_description: Audit each deduction on an Indian health-insurance claim
---

# ClaimShield demo

Explainer and draft-writer, not legal or financial advice. Verify with your policy document, insurer, or the
Insurance Ombudsman.

Shows the released ClaimShield model's recorded answers on pseudonymised Insurance Ombudsman awards (blind set) and
synthetic test cases, next to the gold answers, and runs the model live on edited cases when the Space has a GPU.
Set the Space variable `CLAIMSHIELD_MODEL` to the model repo id. Built with AutoScientist by Adaption and Adaptive
Data by Adaption.
