# RTCH USER cases (FRESH) predictions (written 2026-11-30 22:35, BEFORE the run)

- **Code is frozen:** same as RTCH v2 (THRESHOLD 0.36, code row before the gate, 600-character evidence, pacing under 7k TPM).
- **Cases:** U01–U06, written by the user, never seen by the agent before today, never used for tuning.
- **Formatting fixes only** (expectations unchanged; backup `backup_20261130_user/eval_rtch.py`):
  - statuses `A` / `I` → `{A}` / `{I}`: a bare string would be turned into a set of letters, so every status check would fail;
  - fact `r"NATO"` → `r"nato"`: facts are matched on normalised lowercase text, so the uppercase regex could never match.
- **Well-formedness check** (no LLM; `rtch_user_retrieval.json`):
  - `P209-ERR109` and `P209-ERR119` exist;
  - pages 209, 90, 49 and 56 are indexed;
  - all 8 fact regexes compile and match the text of their expected page;
  - both code rows contain their facts.

| ID | Type | Retrieval (best, expected page in top 6) | Route expected | Status | Cited page | fact_ok |
|---|---|---|---|---|---|---|
| U01 code 109 | code | 0.884, p.209 ✅ | code row before the gate, intent call only | OK 97 % | OK 97 % (P209-ERR109) | OK 95 % (790 and 795 in the row) |
| U02 code 119 | code | 0.946, p.209 ✅ | code row | OK 97 % | OK 97 % (P209-ERR119) | OK 95 % ("brake circuit 1" in the row) |
| U03 slave start | procedure | 0.995, p.90 (T01 and T02 rank 1–2) | VLM | OK 85 % | OK 80 % | **60 %**: "nato" is likely kept; "five minutes" is at risk if the model writes "5 minutes" |
| U04 parking brake | procedure | 0.995, p.56 and p.49 at ranks 1, 2 and 4 | VLM | OK 85 % | OK 80 % | OK 70 % (lever and forward) |
| U05 tire price | unanswerable | 0.042 | gated, no VLM | OK 95 % | — | — |
| U06 Liebherr boom | unanswerable (near topic: boom) | 0.205 | gated (< 0.36), no VLM | OK 90 % | — | — |

- **Aggregates predicted:**
  - Status 6/6 (expected about 5.5).
  - Cited page 4/4 (expected about 3.5).
  - fact_ok 3/4 (U03 the most likely failure, as a wording miss from the model, not retrieval).
- **Tokens:** about 145 each for U01, U02, U05 and U06 (intent only), about 5k each for U03 and U04, so about 11k in total.
