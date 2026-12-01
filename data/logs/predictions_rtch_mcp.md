# RTCH MCP predictions (written 2026-11-30, BEFORE the run)

- **Code under test:**
  - per-domain MCP registry: RTCH demo registry (**fictional**), `data/maintenance_rtch.sqlite` (the run uses its own `rtch_mcp_<ts>.sqlite`);
  - machine taken from the question (`RTCH-0\d`), or a clarification question when there is none;
  - MCP output rendered as English sentences;
  - English ticket title built by code.
- **Unchanged:** THRESHOLD 0.36, gate, guard, retrieval, code-row shortcut.
- **Cases:** M1–M4, drafted by the agent before this run (not user-written, so not FRESH).

| ID | Question / options | Route expected | Status | Specific check | fact_ok |
|---|---|---|---|---|---|
| M1 | "Has RTCH-02 had error 119 before?" + history | analyze → RTCH-02 → retrieve (row 119 by exact lookup) → MCP for RTCH-02 only → gate passes → VLM | OK 85 % | **cites `MCP-get_equipment_history`: 70 %** (main risk: the model cites only row 119, which is also in the evidence) | OK 75 % (INC-R201/R204 or a date) |
| M2 | "RTCH-02 shows error 119: prepare a maintenance ticket." + ticket, approve | ticket so no shortcut → VLM → draft (RTCH-02, "RTCH-02 — Error 119: No pressure - brake circuit 1") → approve → MD-00001 | OK 85 % | ticket created 85 %; title as above 90 % if answered (row in evidence by exact lookup) | OK 80 % |
| M3 | "RTCH-01 shows error 1441: prepare a maintenance ticket." + ticket, reject | VLM → draft (RTCH-01) → reject | OK 85 % | no ticket 85 % (KO only if the answer is not `answered`, so no draft) | OK 80 % |
| M4 | "Show me the maintenance history of the machine." + history | no machine → clarification "Which machine is concerned: RTCH-01 or RTCH-02?", no MCP, no retrieval | OK 98 % | 0 MCP calls | — |

- **Tokens:** intent about 150 each; VLM about 5k each (M1–M3; M1 a bit more because of the MCP sentences); total about 16k.
- **Ollama fallback:** skipped. The Ollama server is not running (port 11434 refused, although `ollama.exe` is installed). I did not start it.
