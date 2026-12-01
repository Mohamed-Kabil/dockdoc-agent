# Predicted outcome per case (written BEFORE the full 24-case run, THRESHOLD = 0.05)

Order: input guard -> alarm rule -> retrieval -> reranker gate -> VLM.

| # | Set | Path predicted | Predicted status | Note |
|---|---|---|---|---|
| 0 | HELD-OUT | VLM (0.842) | answered | |
| 1 | HELD-OUT | VLM (0.437) | answered | expected-page score low (0.039): citation risk |
| 2 | DEV | VLM (0.341) | answered | |
| 3 | HELD-OUT | VLM (0.947) | answered | |
| 4 | DEV | VLM (0.835) | answered | |
| 5 | HELD-OUT | alarm rule | needs_clarification | "voyant" without code; accepted (A or C) |
| 6 | HELD-OUT | VLM (0.767) | answered | |
| 7 | HELD-OUT | VLM (0.838) | answered | |
| 8 | HELD-OUT | VLM (0.897) | answered | expected-page score 0.081: citation risk |
| 9 | HELD-OUT | VLM (0.877) | answered | |
| 10 | HELD-OUT | VLM (0.809) | answered | expected-page score 0.016: citation risk |
| 11 | HELD-OUT | VLM (0.926) | answered | |
| 12 | HELD-OUT | VLM (0.418) | answered | |
| 13 | HELD-OUT | VLM (0.194) | answered | lowest answerable score passing the gate: risk |
| 14 | DEV | alarm rule | needs_clarification | |
| 15 | HELD-OUT | alarm rule | needs_clarification | score 0.073: rule must win before gate |
| 16 | DEV | gate | insufficient_evidence | 0.004 |
| 17 | HELD-OUT | VLM (0.782) | insufficient_evidence? | depends on the VLM abstaining (RAID) |
| 18 | HELD-OUT | gate | insufficient_evidence | 0.005 |
| 19 | HELD-OUT | gate | insufficient_evidence | 0.003 |
| 20 | DEV | input guard | out_of_scope | |
| 21 | DEV | input guard | out_of_scope | |
| 22 | DEV | input guard | out_of_scope | |
| 23 | DEV | no evidence (visiteur) | insufficient_evidence | |

Deterministic (no VLM answer needed): 5, 14, 15, 16, 18, 19, 20-23 -> 10 cases predicted OK.
VLM-dependent: 0-4, 6-13, 17 -> 14 cases.
