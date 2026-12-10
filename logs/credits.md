# Adaption credit log

Budget: configs/budget.yaml. 'estimate' rows are quotes; 'run' rows are spent.

| time (IST) | stage | job | credits | status | ref |
|---|---|---|---|---|---|
| 2026-12-09 16:51 | invent_reason_phrases | invent 300 reason phrasings | 30.00 | estimate |  |
| 2026-12-09 16:51 | adapt_pilot | adapt pilot 300 rows | 3.00 | estimate |  |
| 2026-12-09 16:51 | adapt_pilot | adapt pilot 300 rows | 3.00 | estimate |  |
| 2026-12-09 16:51 | adapt_pilot | adapt pilot 300 rows | 3.00 | run | 38133b89-e4df-41be-a5cb-73c37a388e78 |
| 2026-12-09 17:07 | adapt_main | adapt train 3000 rows | 30.00 | estimate |  |
| 2026-12-09 17:07 | invent_reason_phrases | invent 200 reason phrasings | 20.00 | estimate |  |
| 2026-12-09 17:07 | adapt_main | adapt train 3000 rows | 30.00 | run | ca0d9ae9-5d21-455c-ad82-575cedd4e62b |
| 2026-12-09 17:07 | invent_reason_phrases | invent 200 reason phrasings | 20.00 | run | 94e52696-aa8e-481e-a142-2f9166421256 |
| 2026-12-09 17:30 | translate_hindi | translate 750 grievances -> hi | 8.00 | estimate |  |
| 2026-12-09 17:30 | translate_hindi | translate 750 grievances -> hi | 8.00 | estimate |  |
| 2026-12-09 17:30 | translate_hindi | translate 750 grievances -> hi | 8.00 | run | 632ace57-d8ab-46ef-8978-113ed0daf12c |
| 2026-12-09 17:31 | reference_llm | qwen3.5-397b on awards(35)+test subset(200)+test_hi(100): ~0.9M in, ~0.5M out tokens (docs rate) | 3.00 | estimate |  |
| 2026-12-09 17:31 | reference_llm | qwen3.5-397b reference baseline (actual billing not exposed by API; logged at quote) | 3.00 | run |  |
| 2026-12-09 20:47 | reference_llm | first reference pass wasted: thinking mode used all 2048 tokens (~0.7M output tokens at docs rate) | 3.00 | run |  |
| 2026-12-09 20:47 | reference_llm | reference re-run with reasoning_effort=none | 3.00 | estimate |  |
| 2026-12-09 20:47 | reference_llm | reference re-run with reasoning_effort=none | 3.00 | run |  |
| 2026-12-09 22:54 | autoscientist_pilot | autoscientist Qwen/Qwen3.5-4B iters=1 on dataset_final_pilot | 0.00 | run (unquoted; see dashboard) | 2d0f7b61-3f1b-465c-a9de-2c2d588a0368 |
| 2026-12-09 23:32 | autoscientist_main | autoscientist Qwen/Qwen3.5-4B iters=3 hp={'training_type': 'lora', 'n_epochs': 3, 'learning_rate': 0.0002} on dataset_final_train | 0.0000 | run (unquoted; see dashboard) | 0d583bb5-34af-42fd-9787-33873456291b |
| 2026-12-10 07:41 | balance_check | dashboard balance reported by the human: 1,184.149 of 1,250 (actual spend to date ~65.85, all stages) | 0.0000 | note |  |
| 2026-12-10 07:43 | adapt_followup | adapt award 1500 rows | 15.0000 | estimate |  |
| 2026-12-10 07:43 | adapt_followup | adapt award 1500 rows | 15.0000 | estimate |  |
| 2026-12-10 07:44 | adapt_followup | adapt award 1500 rows | 15.0000 | run | 17dd336b-144a-48f2-95b8-a9ba05fc3c7a |
| 2026-12-10 07:50 | reference_llm | qwen3.5-397b reference on blind awards2 (29 cases, ~0.1M in / ~0.06M out at docs rate) | 0.3000 | estimate |  |
| 2026-12-10 07:50 | reference_llm | qwen3.5-397b reference on blind awards2 (29 cases) | 0.3000 | run |  |
| 2026-12-10 07:50 | reference_llm | qwen3.5-397b: call 1 (604 in / 729 out) | 0.0029 | run |  |
| 2026-12-10 07:50 | reference_llm | qwen3.5-397b: call 2 (554 in / 564 out) | 0.0023 | run |  |
| 2026-12-10 07:50 | reference_llm | qwen3.5-397b: call 3 (516 in / 520 out) | 0.0021 | run |  |
| 2026-12-10 07:51 | reference_llm | qwen3.5-397b: call 4 (502 in / 615 out) | 0.0024 | run |  |
| 2026-12-10 07:51 | reference_llm | qwen3.5-397b: call 5 (598 in / 573 out) | 0.0023 | run |  |
| 2026-12-10 07:51 | reference_llm | qwen3.5-397b: call 6 (555 in / 493 out) | 0.0021 | run |  |
| 2026-12-10 07:51 | reference_llm | qwen3.5-397b: call 7 (622 in / 739 out) | 0.0029 | run |  |
| 2026-12-10 07:51 | reference_llm | qwen3.5-397b: call 8 (554 in / 601 out) | 0.0024 | run |  |
| 2026-12-10 07:51 | reference_llm | qwen3.5-397b: call 9 (516 in / 617 out) | 0.0024 | run |  |
| 2026-12-10 07:52 | reference_llm | qwen3.5-397b: call 10 (609 in / 816 out) | 0.0032 | run |  |
| 2026-12-10 07:52 | reference_llm | qwen3.5-397b: call 11 (510 in / 547 out) | 0.0022 | run |  |
| 2026-12-10 07:52 | reference_llm | qwen3.5-397b: call 12 (637 in / 670 out) | 0.0027 | run |  |
| 2026-12-10 07:52 | reference_llm | qwen3.5-397b: call 13 (589 in / 2048 out) | 0.0075 | run |  |
| 2026-12-10 07:52 | reference_llm | qwen3.5-397b: call 14 (537 in / 947 out) | 0.0036 | run |  |
| 2026-12-10 07:53 | reference_llm | qwen3.5-397b: call 15 (568 in / 1616 out) | 0.0060 | run |  |
| 2026-12-10 07:53 | reference_llm | qwen3.5-397b: call 16 (482 in / 507 out) | 0.0020 | run |  |
| 2026-12-10 07:53 | reference_llm | qwen3.5-397b: call 17 (467 in / 493 out) | 0.0020 | run |  |
| 2026-12-10 07:53 | reference_llm | qwen3.5-397b: call 18 (520 in / 973 out) | 0.0037 | run |  |
| 2026-12-10 07:53 | reference_llm | qwen3.5-397b: call 19 (479 in / 635 out) | 0.0025 | run |  |
| 2026-12-10 07:53 | reference_llm | qwen3.5-397b: call 20 (473 in / 586 out) | 0.0023 | run |  |
| 2026-12-10 07:53 | reference_llm | qwen3.5-397b: call 21 (489 in / 516 out) | 0.0021 | run |  |
| 2026-12-10 07:53 | reference_llm | qwen3.5-397b: call 22 (483 in / 487 out) | 0.0019 | run |  |
| 2026-12-10 07:53 | reference_llm | qwen3.5-397b: call 23 (482 in / 491 out) | 0.0020 | run |  |
| 2026-12-10 07:54 | reference_llm | qwen3.5-397b: call 24 (853 in / 1288 out) | 0.0050 | run |  |
| 2026-12-10 07:54 | reference_llm | qwen3.5-397b: call 25 (759 in / 1116 out) | 0.0043 | run |  |
| 2026-12-10 07:54 | reference_llm | qwen3.5-397b: call 26 (523 in / 567 out) | 0.0023 | run |  |
| 2026-12-10 07:54 | reference_llm | qwen3.5-397b: call 27 (491 in / 447 out) | 0.0018 | run |  |
| 2026-12-10 07:54 | reference_llm | qwen3.5-397b: call 28 (479 in / 494 out) | 0.0020 | run |  |
| 2026-12-10 07:54 | reference_llm | qwen3.5-397b: call 29 (461 in / 687 out) | 0.0027 | run |  |
| 2026-12-10 07:59 | reference_llm | qwen3.5-397b re-run on corrected blind awards2 (29 cases) | 0.3000 | run |  |
| 2026-12-10 08:00 | reference_llm | qwen3.5-397b: call 1 (624 in / 633 out) | 0.0026 | run |  |
| 2026-12-10 08:00 | reference_llm | qwen3.5-397b: call 2 (554 in / 615 out) | 0.0024 | run |  |
| 2026-12-10 08:00 | reference_llm | qwen3.5-397b: call 3 (516 in / 556 out) | 0.0022 | run |  |
| 2026-12-10 08:00 | reference_llm | qwen3.5-397b: call 4 (502 in / 583 out) | 0.0024 | run |  |
| 2026-12-10 08:00 | reference_llm | qwen3.5-397b: call 5 (598 in / 638 out) | 0.0025 | run |  |
| 2026-12-10 08:00 | reference_llm | qwen3.5-397b: call 6 (555 in / 510 out) | 0.0021 | run |  |
| 2026-12-10 08:00 | reference_llm | qwen3.5-397b: call 7 (622 in / 916 out) | 0.0036 | run |  |
| 2026-12-10 08:00 | reference_llm | qwen3.5-397b: call 8 (568 in / 576 out) | 0.0023 | run |  |
| 2026-12-10 08:01 | reference_llm | qwen3.5-397b: call 9 (516 in / 493 out) | 0.0020 | run |  |
| 2026-12-10 08:01 | reference_llm | qwen3.5-397b: call 10 (623 in / 809 out) | 0.0032 | run |  |
| 2026-12-10 08:01 | reference_llm | qwen3.5-397b: call 11 (510 in / 538 out) | 0.0021 | run |  |
| 2026-12-10 08:01 | reference_llm | qwen3.5-397b: call 12 (549 in / 2048 out) | 0.0075 | run |  |
| 2026-12-10 08:02 | reference_llm | qwen3.5-397b: call 13 (589 in / 850 out) | 0.0033 | run |  |
| 2026-12-10 08:02 | reference_llm | qwen3.5-397b: call 14 (523 in / 774 out) | 0.0030 | run |  |
| 2026-12-10 08:02 | reference_llm | qwen3.5-397b: call 15 (568 in / 984 out) | 0.0038 | run |  |
| 2026-12-10 08:02 | reference_llm | qwen3.5-397b: call 16 (482 in / 701 out) | 0.0027 | run |  |
| 2026-12-10 08:02 | reference_llm | qwen3.5-397b: call 17 (467 in / 515 out) | 0.0020 | run |  |
| 2026-12-10 08:02 | reference_llm | qwen3.5-397b: call 18 (520 in / 748 out) | 0.0029 | run |  |
| 2026-12-10 08:02 | reference_llm | qwen3.5-397b: call 19 (479 in / 551 out) | 0.0022 | run |  |
| 2026-12-10 08:02 | reference_llm | qwen3.5-397b: call 20 (473 in / 520 out) | 0.0021 | run |  |
| 2026-12-10 08:03 | reference_llm | qwen3.5-397b: call 21 (489 in / 541 out) | 0.0022 | run |  |
| 2026-12-10 08:03 | reference_llm | qwen3.5-397b: call 22 (483 in / 492 out) | 0.0020 | run |  |
| 2026-12-10 08:03 | reference_llm | qwen3.5-397b: call 23 (482 in / 592 out) | 0.0023 | run |  |
| 2026-12-10 08:03 | reference_llm | qwen3.5-397b: call 24 (853 in / 1326 out) | 0.0051 | run |  |
| 2026-12-10 08:03 | reference_llm | qwen3.5-397b: call 25 (773 in / 1114 out) | 0.0043 | run |  |
| 2026-12-10 08:03 | reference_llm | qwen3.5-397b: call 26 (523 in / 543 out) | 0.0022 | run |  |
| 2026-12-10 08:03 | reference_llm | qwen3.5-397b: call 27 (491 in / 470 out) | 0.0019 | run |  |
| 2026-12-10 08:03 | reference_llm | qwen3.5-397b: call 28 (479 in / 494 out) | 0.0020 | run |  |
| 2026-12-10 08:03 | reference_llm | qwen3.5-397b: call 29 (461 in / 686 out) | 0.0027 | run |  |
| 2026-12-10 08:06 | autoscientist_followup | autoscientist Qwen/Qwen3.5-4B iters=2 hp={'training_type': 'lora', 'n_epochs': 3, 'learning_rate': 0.0002} on dataset_final_followup | 0.0000 | run (unquoted; see dashboard) | 100984a4-f12b-4742-8082-deeb60cd1deb |
| 2026-12-11 01:17 | reference_llm | qwen3.5-397b on awards3 (43 cases), worst case ~0.6; cap raised 10 -> 12 with human approval | 0.60 | estimate |  |
| 2026-12-11 01:17 | reference_llm | qwen3.5-397b: call 1 (621 in / 517 out) | 0.0022 | run |  |
| 2026-12-11 01:17 | reference_llm | qwen3.5-397b: call 2 (600 in / 768 out) | 0.0030 | run |  |
| 2026-12-11 01:18 | reference_llm | qwen3.5-397b: call 3 (557 in / 677 out) | 0.0026 | run |  |
| 2026-12-11 01:18 | reference_llm | qwen3.5-397b: call 4 (483 in / 533 out) | 0.0022 | run |  |
| 2026-12-11 01:18 | reference_llm | qwen3.5-397b: call 5 (553 in / 477 out) | 0.0019 | run |  |
| 2026-12-11 01:18 | reference_llm | qwen3.5-397b: call 6 (571 in / 514 out) | 0.0022 | run |  |
| 2026-12-11 01:19 | reference_llm | qwen3.5-397b: call 7 (535 in / 524 out) | 0.0021 | run |  |
| 2026-12-11 01:19 | reference_llm | qwen3.5-397b: call 8 (598 in / 661 out) | 0.0026 | run |  |
| 2026-12-11 01:19 | reference_llm | qwen3.5-397b: call 9 (628 in / 586 out) | 0.0024 | run |  |
| 2026-12-11 01:19 | reference_llm | qwen3.5-397b: call 10 (595 in / 595 out) | 0.0024 | run |  |
| 2026-12-11 01:19 | reference_llm | qwen3.5-397b: call 11 (603 in / 630 out) | 0.0026 | run |  |
| 2026-12-11 01:20 | reference_llm | qwen3.5-397b: call 12 (611 in / 1190 out) | 0.0045 | run |  |
| 2026-12-11 01:20 | reference_llm | qwen3.5-397b: call 13 (538 in / 495 out) | 0.0020 | run |  |
| 2026-12-11 01:20 | reference_llm | qwen3.5-397b: call 14 (556 in / 484 out) | 0.0020 | run |  |
| 2026-12-11 01:20 | reference_llm | qwen3.5-397b: call 15 (508 in / 493 out) | 0.0020 | run |  |
| 2026-12-11 01:20 | reference_llm | qwen3.5-397b: call 16 (547 in / 537 out) | 0.0022 | run |  |
| 2026-12-11 01:20 | reference_llm | qwen3.5-397b: call 17 (516 in / 547 out) | 0.0022 | run |  |
| 2026-12-11 01:21 | reference_llm | qwen3.5-397b: call 18 (550 in / 550 out) | 0.0022 | run |  |
| 2026-12-11 01:21 | reference_llm | qwen3.5-397b: call 19 (596 in / 585 out) | 0.0024 | run |  |
| 2026-12-11 01:21 | reference_llm | qwen3.5-397b: call 20 (563 in / 613 out) | 0.0024 | run |  |
| 2026-12-11 01:21 | reference_llm | qwen3.5-397b: call 21 (619 in / 929 out) | 0.0036 | run |  |
| 2026-12-11 01:21 | reference_llm | qwen3.5-397b: call 22 (549 in / 493 out) | 0.0021 | run |  |
| 2026-12-11 01:21 | reference_llm | qwen3.5-397b: call 23 (566 in / 680 out) | 0.0027 | run |  |
| 2026-12-11 01:21 | reference_llm | qwen3.5-397b: call 24 (533 in / 440 out) | 0.0018 | run |  |
| 2026-12-11 01:22 | reference_llm | qwen3.5-397b: call 25 (600 in / 1503 out) | 0.0056 | run |  |
| 2026-12-11 01:22 | reference_llm | qwen3.5-397b: call 26 (623 in / 594 out) | 0.0024 | run |  |
| 2026-12-11 01:22 | reference_llm | qwen3.5-397b: call 27 (645 in / 575 out) | 0.0024 | run |  |
| 2026-12-11 01:22 | reference_llm | qwen3.5-397b: call 28 (503 in / 571 out) | 0.0022 | run |  |
| 2026-12-11 01:22 | reference_llm | qwen3.5-397b: call 29 (642 in / 755 out) | 0.0030 | run |  |
| 2026-12-11 01:22 | reference_llm | qwen3.5-397b: call 30 (564 in / 795 out) | 0.0031 | run |  |
| 2026-12-11 01:22 | reference_llm | qwen3.5-397b: call 31 (585 in / 499 out) | 0.0021 | run |  |
| 2026-12-11 01:23 | reference_llm | qwen3.5-397b: call 32 (587 in / 941 out) | 0.0036 | run |  |
| 2026-12-11 01:23 | reference_llm | qwen3.5-397b: call 33 (604 in / 651 out) | 0.0026 | run |  |
| 2026-12-11 01:23 | reference_llm | qwen3.5-397b: call 34 (540 in / 518 out) | 0.0021 | run |  |
| 2026-12-11 01:23 | reference_llm | qwen3.5-397b: call 35 (804 in / 1414 out) | 0.0054 | run |  |
| 2026-12-11 01:23 | reference_llm | qwen3.5-397b: call 36 (958 in / 2048 out) | 0.0077 | run |  |
| 2026-12-11 01:24 | reference_llm | qwen3.5-397b: call 37 (874 in / 2048 out) | 0.0077 | run |  |
| 2026-12-11 01:24 | reference_llm | qwen3.5-397b: call 38 (729 in / 1085 out) | 0.0042 | run |  |
| 2026-12-11 01:24 | reference_llm | qwen3.5-397b: call 39 (1041 in / 2009 out) | 0.0076 | run |  |
| 2026-12-11 01:25 | reference_llm | qwen3.5-397b: call 40 (1032 in / 1770 out) | 0.0067 | run |  |
| 2026-12-11 01:25 | reference_llm | qwen3.5-397b: call 41 (586 in / 444 out) | 0.0019 | run |  |
| 2026-12-11 01:25 | reference_llm | qwen3.5-397b: call 42 (764 in / 1192 out) | 0.0046 | run |  |
| 2026-12-11 01:25 | reference_llm | qwen3.5-397b: call 43 (605 in / 640 out) | 0.0026 | run |  |
