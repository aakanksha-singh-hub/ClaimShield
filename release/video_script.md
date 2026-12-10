# Video script (target 2:00; confirm the limit on the HackCulture submission form)

Screen recording with voice-over. Numbers come from `release/submission.md`; re-check them before recording.

**0:00–0:15 The problem** (site, title page)
"Indian health insurers often pay less than the bill. In 35 Ombudsman awards we rebuilt line by line, the
Ombudsman set aside 47 of 96 deductions, worth 7.3 lakh rupees. Every one of those needed a complaint."

**0:15–0:45 The idea** (site, chapter III: scroll so the red pen crosses out the deductions)
"ClaimShield is a 4-billion-parameter open model. Give it the policy terms, the bill and the insurer's
deduction sheet, and for every deduction it says valid or not, cites the clause, computes the rupees you can
recover and drafts the grievance letter, in English or Hindi."

**0:45–1:15 The demo** (Hugging Face Space: pick a "Real award (fresh set)" case)
"Here's a real Ombudsman case the model never saw. Line by line: its verdict, the clause, the rupees owed, and
the Ombudsman's actual decision next to it. Then the draft letter, ready to send."

**1:15–1:45 The evidence** (site results, or the Visualize "real awards" board)
"Training data didn't exist, so we built it: a rule engine over 8 real policy wordings gives exact answers;
Adaptive Data by Adaption rewrote and translated it; AutoScientist by Adaption fine-tuned a 4-billion-parameter
model. On practice cases it goes from 16% to 93% of deductions fully right. On 43 real Ombudsman cases collected
after training, it goes from 29% to 52%, as good as a model a hundred times its size, and its estimate of what
you're owed is three times closer."

**1:45–2:00 Close** (Hugging Face / Kaggle pages)
"Model, dataset, scorer and every prediction are open on Hugging Face and Kaggle. It's an explainer and a
draft-writer, not legal or financial advice."
