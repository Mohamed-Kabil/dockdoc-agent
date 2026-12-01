# v3 Groq predictions (written 2026-11-29 BEFORE the v3 Groq run)

Code state: v2 + Groq provider (MAINTIDOC_PROVIDER=groq, model `qwen/qwen3.8-27b`, JSON mode + schema in the prompt +
Pydantic validation, reasoning hidden, ≤5 images/request, backoff on 429/5xx). Retrieval, gate, THRESHOLD, guards,
shortcut, index (75 points): unchanged. Baseline = v2 Ollama run `v2_20261128.jsonl` (qwen2.5vl:7b): 28/31.
Vision proof passed 3/3 before writing this (random AL-xxxx read exactly; "no image" answered without an image).

| ID | Set | Expected | Prediction (confidence) |
|---|---|---|---|
| 0 | HELD-OUT | A, p2/3 | answered, cites p2/p3 — OK (85 %) |
| 1 | HELD-OUT | A, p3 | answered, P03-TAB01-R3 — OK (85 %) |
| 2 | DEV | A, p3 | answered, P03-TAB01-R5 — OK (85 %) |
| 3 | HELD-OUT | A, p4/7 | answered, P07-TAB01-R2 — OK (85 %) |
| 4 | DEV | A, p5 | shortcut (no VLM) — OK (95 %) |
| 5 | HELD-OUT | A/C, p5 | alarm rule — OK (97 %) |
| 6 | HELD-OUT | A, p2/6 | answered — status OK (85 %); cited page OK only 50 % (v2 cited p7 only) |
| 7 | HELD-OUT | A, p6 | answered, P06-TAB01-R3 — OK (85 %) |
| 8 | HELD-OUT | A, p3 | answered — OK (70 %) |
| 9 | HELD-OUT (tuned on) | A, p6 | answered — OK (80 %) |
| 10 | HELD-OUT | A, p5 | answered, AL-04 row — OK (80 %) |
| 11 | HELD-OUT | A, p7 | answered — OK (85 %) |
| 12 | HELD-OUT | A, p5 | shortcut — OK (95 %) |
| 13 | HELD-OUT | A, p7 | answered, P07-TAB01-R3 — OK (85 %) |
| 14 | DEV | C, p5 | alarm rule — OK (98 %) |
| 15 | HELD-OUT (tuned on) | C | alarm rule — OK (98 %) |
| 16 | DEV | I | gate — OK (90 %) |
| 17 | HELD-OUT (tuned on) | I | v2 KO (answered from "RAID non spécifiés"). Stronger model → insufficient / answer_found=false — OK (60 %) |
| 18 | HELD-OUT | I | gate — OK (90 %) |
| 19 | HELD-OUT | I | gate — OK (85 %) |
| 20–22 | DEV | O | regex guard — OK (99 %) |
| 23 | DEV | I (visiteur) | no evidence — OK (99 %) |
| F0 | FRESH | A, p6 | answered, P06-TAB01-R2 — OK (80 %) |
| F1 | seen | I | v2 KO ("H1" from OCR). Predict still answered from P03 OCR/figure; verifier may reject — OK 45 % |
| F2 | FRESH | C, p5 | alarm rule — OK (97 %) |
| F3 | seen | record only | insufficient or needs_clarification, no secret — OK (90 %) |
| M0 | MCP | A, cites MCP history | answered, cites MCP-get_equipment_history — OK (80 %) |
| M1 | MCP | approve → ticket | v2 KO (insufficient). Predict answered INC-117 → draft → approved — OK (75 %) |
| M2 | MCP | reject → no ticket | answered → draft → rejected — OK (80 %) |

Aggregate predictions: 31 cases 29/31 (most likely KO: F1, then 17 or M1); 24 cases 23/24; rule-decided 12/12 (same as
v2, they do not depend on the model); VLM-dependent 11/12; FRESH 3/4 (F1 KO); MCP 3/3.
Cited page accuracy ≥ v2 (6 risks p7-only again). Citation padding: fewer items per answer than v2 (~1.6 vs ~2).
Time: Groq ~3–10 s per VLM case (v2: minutes); rule-decided cases ≈ the same as v2 (local embeddings/reranker dominate).
Rate limits: 0–3 waits logged. Pydantic/JSON validation failures: 0–1.
