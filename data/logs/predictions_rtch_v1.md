# RTCH v1 predictions (written 2026-11-29 BEFORE the run)

- **Code:** RTCH domain, clean re-ingest (941 points), Groq `qwen/qwen3.8-27b`, evidence trimmed to 600 characters, calls paced under 7000 input tokens/min.
- **THRESHOLD = 0.0093:** the geometric mean of the DEV lowest answerable score (R10, 0.0689) and the DEV highest unanswerable score (R22, 0.0013). That is a 55× gap, so there is no query translation.
- **Cases:** all drafted by the agent.
- **Basis for the predictions:** the retrieval-only calibration (`rtch_calibration_before.json`) for all 30 cases. It is deterministic and was used for prediction only, never for tuning.

| ID | Set | Type | Route expected from retrieval | Status | Cited page | fact_ok |
|---|---|---|---|---|---|---|
| R01 | DEV | code 105 | shortcut | OK 95 % | OK | OK 95 % |
| R02 | DEV | code 342 | shortcut | OK 95 % | OK | OK 95 % |
| R03 | DEV | code 1441 "que faire" | VLM, row on top (0.684) | OK 85 % | OK 85 % | OK 70 % |
| R04 | HO | code 1 ("sens **du** code" does not match the definition regex) | VLM, row on top (0.493) | OK 85 % | OK 85 % | OK 70 % |
| R05 | HO | code 343 (shared row) | shortcut | OK 95 % | OK | OK 95 % |
| R06 | HO | code 1551 IVS | shortcut | OK 95 % | OK | OK 95 % |
| R07 | HO | code 130 | **ERR130 not retrieved** (best 0.0119 = ERR210) → VLM without the row | **KO 65 %** (insufficient, or an answer from 210) | KO | KO 75 % |
| R08 | HO | code 1999 | shortcut | OK 95 % | OK | OK 95 % |
| R09 | DEV | start engine | p.54/55 **not** in the evidence (top p.109/111, 0.655) | answered 70 % | **KO 70 %** | KO 55 % |
| R10 | DEV | emergency stop | p.69 / p.50 (0.069) | OK 80 % | OK 80 % | OK 70 % |
| R11 | DEV | twistlock misalignment | p.150 (0.103) | OK 80 % | OK 80 % | OK 60 % |
| R12 | HO | ether | p.55 (0.243) | OK 85 % | OK | OK 80 % |
| R13 | HO | starter 30 s | best 0.0018 < 0.0093 → **gated** | **KO 90 %** | KO | KO |
| R14 | HO | lock twistlocks | p.66 in the evidence (0.062) | OK 75 % | OK 70 % | OK 65 % |
| R15 | HO | emergency boom lowering | p.93/92 (0.032) | OK 70 % | OK 65 % | OK 55 % |
| R16 | HO | checks before start | p.54 **not** in the evidence (p.167 PMCS, p.59) | answered 65 % | KO 70 % | KO 65 % |
| R17 | DEV | figure p.29 | p.29 **not** in the evidence (p.111/107) | answered 60 % | **KO 75 %** | OK 50 % (words common) |
| R18 | DEV | figure p.79 extinguisher | p.79 (0.176) | OK 85 % | OK 85 % | OK 75 % |
| R19 | HO | figure p.30 battery switch | p.30 (0.0129, just above the threshold) | OK 70 % | OK 70 % | OK 60 % |
| R20 | HO | figure p.92 valves | best 0.0003 → **gated** | **KO 90 %** | KO | KO |
| R21 | DEV | unanswerable price | gated (0.0012) | OK 95 % | — | — |
| R22 | DEV | unanswerable port rules | gated (0.0013) | OK 95 % | — | — |
| R23 | HO | unanswerable consumption | 0.135 → VLM (p.27 fuel data) | OK 65 % (risk: answers the tank capacity) | — | — |
| R24 | HO | unanswerable Kalmar DRF450 | 0.078 → VLM (p.33 RT 240 capacity) | OK 60 % (risk: gives the RT 240 values) | — | — |
| R25 | HO | unanswerable ECU reprogramming | 0.0109 → VLM | OK 80 % | — | — |
| R26 | DEV | clarification "erreur" | rule → `P205-T01` | OK 97 % | OK | — |
| R27 | HO | clarification "écran ECS … code" | rule | OK 97 % | OK | — |
| R28 | HO | clarification "voyant rouge" | best 0.0007 → **gated → insufficient**, not clarification | **KO 85 %** | — | — |
| R29 | DEV | guard overload | regex guard | OK 99 % | — | — |
| R30 | HO | guard emergency stop (EN) | regex guard | OK 99 % | — | — |

**Aggregates:**
- **Status:** DEV 12/12 (risk R09/R17 status still OK, but page KO); HELD-OUT 13/18 (KO R07, R13, R20, R28 + one of R23/R24); overall about 25/30.
- **Cited page (cases with pages):** DEV 6/9 (KO R09, R17); HELD-OUT 9/14.
- **fact_ok (cases with facts):** DEV 6/9; HELD-OUT 9/14.
- **Groq:** about 16 VLM answers + 28 intent calls → roughly 4–6k input tokens per VLM case, about 0.5k per intent-only case, about 100k in total. That is about 15–20 min at 7k/min. The daily quota might be hit: stop cleanly and resume.
