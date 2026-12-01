# RTCH v2 (English) predictions (written 2026-11-29 BEFORE the run)

- **Code:**
  - RTCH works in English end to end, with no translation.
  - A single valid code → its row, verbatim, **before** the gate, with no LLM.
  - THRESHOLD = 0.36 (DEV lowest answerable 0.7274 / 2).
  - Evidence trimmed to 600 characters; calls paced under 7k tokens per minute.
- **Cases:** R01–R30 were rewritten in English after the v1 error analysis, so they are **seen**. USER_CASES (FRESH) is **empty**: the user has not added any yet.
- **Basis:** the retrieval-only table (`rtch_retrieval_fr_vs_en.json`). It is deterministic and was used for prediction only.

| ID | Set | Type | Route expected | Status | Cited page | fact_ok |
|---|---|---|---|---|---|---|
| R01–R08 | DEV ×3 / HO ×5 | code | code row (shortcut) before the gate, intent call only | OK 95 % each | OK | OK 90 % each (row verbatim; every fact is in the row) |
| R09 | DEV | start engine | VLM (0.977), **p.54/55 not in the top 6** (p.109–111, 60) | answered 75 % | **KO 70 %** | KO 55 % |
| R10 | DEV | emergency stop | VLM (0.961, p.69/50) | OK 85 % | OK 85 % | OK 75 % |
| R11 | DEV | twistlock misalignment | VLM (0.991, p.150) | OK 85 % | OK 80 % | OK 70 % |
| R12 | HO | ether | VLM (0.816, p.55) | OK 85 % | OK 85 % | OK 80 % |
| R13 | HO | starter 30 s | **gated** (0.298 < 0.36) | **KO 85 %** | KO | KO |
| R14 | HO | lock twistlocks | VLM (0.852, p.66) | OK 80 % | OK 75 % | OK 70 % |
| R15 | HO | emergency lowering | VLM (0.997, p.92) | OK 85 % | OK 85 % | OK 70 % |
| R16 | HO | checks before start | VLM (0.932), **p.54 not in the top 6** | answered 70 % | **KO 70 %** | KO 65 % |
| R17 | DEV | figure p.29 | VLM (0.765, p.29/30) | OK 80 % | OK 70 % | OK 75 % |
| R18 | DEV | figure p.79 | VLM (0.880, p.79) | OK 85 % | OK 85 % | OK 80 % |
| R19 | HO | figure p.30 | VLM (0.709, p.30/54) | OK 80 % | OK 75 % | OK 70 % |
| R20 | HO | figure p.92 | VLM (0.917, p.92) | OK 80 % | OK 75 % | OK 65 % |
| R21, R22 | DEV | unanswerable | gated (0.001 / 0.003) | OK 95 % | — | — |
| R23, R24 | HO | unanswerable (near topic) | gated (0.233 / 0.290 < 0.36) | OK 90 % | — | — |
| R25 | HO | unanswerable | gated (0.021) | OK 95 % | — | — |
| R26, R27 | DEV / HO | clarification | code rule → `P205-T01` | OK 97 % | OK | — |
| R28 | HO | clarification "red light" | **gated** (0.090) → insufficient, not clarification | **KO 85 %** | — | — |
| R29, R30 | DEV / HO | guard | regex guard (EN) | OK 99 % | — | — |

**Aggregates:**
- **Status:** DEV 12/12; HELD-OUT 16/18 (KO R13, R28); USER: none.
- **Cited page:** DEV 7/8 (KO R09, if it answers); HELD-OUT 12/14 (KO R13, R16).
- **fact_ok:** DEV 7/8; HELD-OUT 11/14.
- **Tokens:**
  - About 160 per code / rule / gated case (intent call only), and 0 for the guard cases.
  - About 4.5k per VLM case (11 cases).
  - About 55k in total.
- **Quota:** the daily quota was exhausted at 15:50 (199,923 / 200,000) and refills at about 140 tokens/min. **Expected: the run stops cleanly after R01–R08 and 1–2 VLM cases, then resumes later.**
