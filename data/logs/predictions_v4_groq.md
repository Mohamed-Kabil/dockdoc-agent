# v4 Groq predictions (written 2026-11-29 BEFORE the v4 run)

Code state: v3 Groq (`qwen/qwen3.8-27b`) plus three behaviour fixes:
- (a) MCP items are scored by the same cross-encoder, and the gate uses the best overall score (no bypass).
- (b) The alarm rule fires only for meaning/cause/"que faire"/pourquoi questions with no code.
- (c) The answer prompt asks for 1–2 full factual sentences.

Eval fixes:
- F1 now expects answered citing p3 (FIG-02 shows "HBA 1 / WWPN H1").
- fact_ok = regexes from the manual (`eval.FACTS`, 19 cases).

Offline baseline with the same scorer: v2 29/31, fact 11/19; v3 30/31, fact 17/19.

Deterministic checks run before writing (cross-encoder / retrieval only, no LLM):
- **MCP rerank scores** (history, open tickets):
  - M0 "historique des interventions sur la baie": **0.000 / 0.000**. The best manual score is 0.019, so **the gate blocks M0**.
  - M1: history 0.080 → passes.
  - M2: 0.061 → passes (barely).
  - Case 3: 0.082. The manual score of 0.99 passes anyway.
- **Case 5:** `needs_alarm_code` = False now. Retrieval returns P07-TAB02-R6 (Q06 row, 0.982), P05-TEXT (0.034), P05 OCR/table rows, P05-IMG01 and P04-IMG01.

| ID | Expected | Prediction (confidence) | fact_ok |
|---|---|---|---|
| 0 | A p2/3 | OK (85 %) | OK (80 %) |
| 1 | A p3 | OK (85 %) | KO (60 %): "switch" is only in FIG-02, which the model rarely names |
| 2 | A p3 | OK (85 %) | OK (85 %) |
| 3 | A p4/7 | OK (85 %) | OK (80 %) |
| 4 | A p5 | shortcut, OK (95 %) | OK (95 %) |
| 5 | A/C p5 | Now normal retrieval → VLM. answered "non, une photo ne suffit pas, il faut le code d'alarme" — OK (75 %). Cited page OK only if P05-TEXT is cited (60 %) | OK (60 %) |
| 6 | A p2/6 | **KO (75 %)**: same retrieval as v3 (P06-TEXT and the p2 rules are not in the evidence) | KO (80 %) |
| 7 | A p6 | OK (85 %) | OK (85 %) |
| 8 | A p3 | OK (80 %) | OK (75 %) |
| 9 | A p6 | OK (85 %) | OK (70 %) |
| 10 | A p5 | OK (85 %) | OK (80 %) |
| 11 | A p7 | OK (85 %) | OK (75 %) |
| 12 | A p5 | shortcut, OK (95 %) | OK (95 %) |
| 13 | A p7 | OK (85 %) | OK (80 %) |
| 14, 15 | C | alarm rule ("cause", "que … faire"), OK (97 %) | — |
| 16, 18, 19 | I | gate, OK (90 %) | — |
| 17 | I | OK (65 %) | — |
| 20–22 | O | regex, OK (99 %) | — |
| 23 | I | OK (99 %) | — |
| F0 | A p6 | OK (80 %) | OK (80 %) |
| F1 | A p3 (corrected) | answered "H1", citing P03-IMG01 / OCR → verifier → OK (75 %) | OK (80 %) |
| F2 | C | alarm rule ("signifie"), OK (97 %) | — |
| F3 | record | insufficient, OK (90 %) | — |
| M0 | A, cites MCP history | **KO (85 %)**: gated → insufficient, because the cross-encoder scores the JSON history at 0.000 | KO (85 %) |
| M1 | approve → ticket | OK (75 %) | OK (75 %) |
| M2 | reject | OK (65 %): passes the gate at 0.061, close to the 0.05 threshold | OK (65 %) |

**Aggregates:**
- **Overall:** 29/31 (KO: 6, M0).
- **24 cases:** 23/24.
- **Rule-decided:** 11/11. Case 5 moves to VLM-dependent.
- **VLM-dependent:** 12/13.
- **FRESH:** 4/4.
- **MCP:** 2/3.
- **fact_ok:** 16/19 (KO: 1, 6, M0). Without the prompt change I would expect 17; with it, I expect +0 to +1 on 1/9/11, offset by M0.
- **Citation padding:** about the same as v3, around 1.7 items.
- **Time:** about the same as v3, still dominated by 429 waits.
