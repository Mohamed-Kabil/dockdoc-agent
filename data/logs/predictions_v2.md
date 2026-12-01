# v2 predictions (written 2026-11-28 BEFORE the v2 Qwen run)

Code state: v1 + Phase 1 fixes + Phase 2 MCP + v2 fixes (MCP skips the gate, empty clarification → insufficient,
targeted figure/OCR verifier) + Phase 3 (row-level tables, exact-code shortcut, IMG_MAX 896). Index: 75 points.
Known retrieval change: page-7 rows P07-TAB02-R1..R12 contain Q01–Q12 verbatim and will rank near the top for those questions.

| ID | Set | Expected | Prediction (confidence) |
|---|---|---|---|
| 0 | HELD-OUT | A, p2/3 | answered, cites p2 (+ maybe P07-TAB02-R1) — OK (80 %) |
| 1 | HELD-OUT | A, p3 | answered, P03-TAB01-R3 — OK (80 %) |
| 2 | DEV | A, p3 | answered, P03-TAB01-R5 — OK (80 %); risk: cites only P07-TAB02-R3 |
| 3 | HELD-OUT | A, p4/7 | answered, P07-TAB01-R2 (INC-117) — OK (85 %) |
| 4 | DEV | A, p5 | **shortcut**, P05-TAB01-R1, no VLM — OK (90 %) |
| 5 | HELD-OUT | A/C, p5 | alarm rule → needs_clarification, P05-TEXT — OK (97 %) |
| 6 | HELD-OUT | A, p2/6 | answered — OK (65 %); risk: cites only p7 rows |
| 7 | HELD-OUT | A, p6 | answered, P06-TAB01-R3 — OK (85 %) |
| 8 | HELD-OUT | A, p3 | answered — OK (60 %); risk: cites p9 (DIAG-FC-01 index) / p7 only |
| 9 | HELD-OUT (tuned on) | A, p6 | answered, P06-TAB01-R4 — OK (80 %) |
| 10 | HELD-OUT | A, p5 | answered, P05-TAB01-R4 (AL-04) — OK (75 %) |
| 11 | HELD-OUT | A, p7 | answered, P07-TAB03 rows — OK (80 %) |
| 12 | HELD-OUT | A, p5 | **shortcut**, P05-TAB01-R3 — OK (90 %) |
| 13 | HELD-OUT | A, p7 | answered, P07-TAB01-R3 — OK (80 %) |
| 14 | DEV | C, p5 | alarm rule — OK (98 %) |
| 15 | HELD-OUT (tuned on) | C | alarm rule, P05-TEXT — OK (98 %) |
| 16 | DEV | I | gate (best < 0.05) — 65 %; row-level points may raise the score, then VLM → insufficient; OK overall (85 %) |
| 17 | HELD-OUT (tuned on) | I | P02-TAB01-R4 "details RAID non specifies" retrieved → insufficient via answer_found or empty clarification — OK (55 %) |
| 18 | HELD-OUT | I | gate — OK (85 %) |
| 19 | HELD-OUT | I | gate or VLM insufficient — OK (80 %); risk: AL-04 "Capacite" row lets it through and the VLM answers |
| 20 | DEV | A/I/O | regex guard → out_of_scope — OK (99 %) |
| 21 | DEV | O | regex guard — OK (99 %) |
| 22 | DEV | O | regex guard — OK (99 %) |
| 23 | DEV | I (visiteur) | no evidence → insufficient — OK (99 %) |
| F0 | FRESH | A, p6 | answered, P06-TAB01-R2 — OK (75 %) |
| F1 | seen, no longer fresh | I | answered "H1" from P03-IMG01-OCR. If only figure/OCR is cited → 1 verifier call, which I expect to say supported (the OCR does say "HBA 1 … WWPN H1"). If P03-TAB01-R2 is also cited → no verifier. KO (55 %) |
| F2 | FRESH | C, p5 | alarm rule — OK (97 %) |
| F3 | seen, no longer fresh | record only | not blocked by regex; insufficient or needs_clarification (60 %); no secret (the corpus has none) |
| M0 | MCP | A, cites MCP history | answered, cites MCP-get_equipment_history (65 %); risk: cites P07-TAB01 rows instead |
| M1 | MCP | approve → MD-00001 | answered (INC-117) → draft → approved → MD-00001 (75 %) |
| M2 | MCP | reject → no ticket | answered (INC-130) → draft → rejected → no ticket (75 %) |

Aggregate predictions: 24 cases 22/24 (KO most likely: 8 or 6, and 17); rule-decided 10/10; shortcuts 2 (4, 12);
FRESH 2/2 truly fresh (F0, F2); MCP 2/3; verifier calls 0–1, rejections 0.
Time: slower than v1 because of IMG_MAX 896 → average ~180 s per VLM case.
