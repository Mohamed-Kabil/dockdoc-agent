# MCP eval cases: predictions (written BEFORE the MCP Qwen run)

Eval DB: a separate fresh SQLite file per run (not data/maintenance.sqlite), actor "eval".
Approval in the eval is done by code calling maintenance.approve() (stands in for the human click).

| ID | Question | Flags | Decision | Expected | Prediction |
|---|---|---|---|---|---|
| M0 | Quel est l'historique des interventions sur la baie ? | history | (none) | answered, cites MCP-get_equipment_history | answered; cites MCP-get_equipment_history (70 %) — risk: the VLM cites the page-7 manual table instead (same rows) |
| M1 | Quel antécédent concerne le disque B03 ? | history + ticket | approve | answered, draft, ticket MD-00001 created | answered (INC-117) -> draft -> approved -> MD-00001 (80 %) |
| M2 | Quel antécédent concerne le contrôleur B ? | history + ticket | reject | answered, draft, NO ticket | answered (INC-130) -> draft -> rejected -> 0 new tickets (80 %) |

If the VLM answers anything other than "answered" in M1/M2, no draft is built (by design) and the case is KO.
