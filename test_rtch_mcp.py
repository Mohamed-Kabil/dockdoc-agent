"""RTCH : registre MCP de DÉMO par machine, identification de la machine, ticket en anglais, interface RTCH.
Vrai serveur MCP (sous-processus stdio, MAINTIDOC_DOMAIN=rtch), vrai LangGraph, modèle factice, base temporaire."""
import hashlib
import re
import sqlite3
from types import SimpleNamespace

import pytest
from streamlit.testing.v1 import AppTest

import agent
import domains
import maintenance as mt
import maintidoc as m
from domains import DOMAINS
from test_maintidoc import boom, draft, fake_vlm
from test_rtch import R, ev_row, rows, rtch  # noqa: F401  fixtures : config RTCH + lignes du tableau 4

SAN_DB = DOMAINS["san"]["mcp_db"]
Q119 = "RTCH-02 shows error 119: prepare a maintenance ticket."


@pytest.fixture(autouse=True)
def rtch_mcp(rtch, rows, tmp_path, monkeypatch):
    for k, v in dict(D=R, NAME="rtch", DB=tmp_path / "maintenance_rtch.sqlite", EQUIPMENT=R["equipment_allowlist"][0]).items():
        monkeypatch.setattr(mt, k, v)
    monkeypatch.setattr(m, "retrieve", lambda *a, **k: [ev_row(rows, "119", 0.9)])
    monkeypatch.setattr(m, "rerank", lambda q, texts: [0.9] * len(texts))  # pas de vrai cross-encoder
    # E1 = ligne 119 ; E2 = MCP-get_equipment_history ; E3 = MCP-get_open_tickets
    monkeypatch.setattr(m, "llm_json", fake_vlm(draft(answer="RTCH-02 had error 119 twice (INC-R201, INC-R204).", ids=["E2"])))


def n_tickets():
    return mt.connect(mt.DB).execute("SELECT COUNT(*) FROM tickets").fetchone()[0]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def test_registre_demo_cite_de_vrais_codes(rows):
    assert R["mcp_db"] != SAN_DB and R["mcp_db"].name == "maintenance_rtch.sqlite"
    for t, d, eq, _, obs in R["history"]:
        code, quoted = re.search(r"error (\d+) displayed(?: again)? \((.+?)\)\.", obs).groups()
        assert eq in R["equipment_allowlist"] and obs.startswith(eq) and d.startswith("2026-"), t
        assert quoted in rows[code]["text"].split("Category/explanation: ")[1], (t, code)  # cohérent avec SA ligne


def test_historique_d_une_seule_machine():
    r = agent.ask("Has RTCH-02 had error 119 before?", history=True, actor="alice")
    mcp = [e for e in r["evidence"] if e["modality"] == "mcp"]
    assert len(mcp) == 2 and {e["equipment_id"] for e in mcp} == {"RTCH-02"}
    hist = mcp[0]["text"]
    assert hist.startswith("Maintenance history of RTCH-02 (demo registry): INC-R201 on 2026-02-09")  # phrases, pas du JSON
    assert "INC-R204" in hist and "RTCH-01" not in hist and "INC-R1" not in hist
    assert mcp[1]["text"] == "Open MaintiDoc tickets for RTCH-02: none."
    assert r["answer"].status == "answered" and [c.element_id for c in r["answer"].citations] == ["MCP-get_equipment_history"]


def test_sans_machine_clarification_sans_mcp(monkeypatch):
    monkeypatch.setattr(mt, "call", boom)
    monkeypatch.setattr(m, "retrieve", boom)
    for kw in (dict(history=True, ticket=True), dict(history=True), dict(ticket=True)):
        r = agent.ask("Show me the maintenance history and prepare a ticket.", actor="alice", **kw)
        a = r["answer"]
        assert a.status == "needs_clarification" and a.clarification_question == "Which machine is concerned: RTCH-01 or RTCH-02?"
        assert "draft" not in r and "__interrupt__" not in r and not a.citations
    assert agent.equipment("RTCH-07 and rtch-01") == "RTCH-01" and agent.equipment("RTCH-01 vs RTCH-02") is None


def ticket_ask(monkeypatch):
    monkeypatch.setattr(m, "llm_json", fake_vlm(draft(answer="No pressure in brake circuit 1: press RESET, finish the mission, "
                                                      "notify maintenance.", ids=["E1"])))
    return agent.ask(Q119, ticket=True, actor="alice")


def test_ticket_rtch02_brouillon_anglais_approuve(monkeypatch):
    san = sha(SAN_DB)
    r = ticket_ask(monkeypatch)
    d = r["draft"]
    assert r["__interrupt__"][0].value == d and n_tickets() == 0  # interrompu : rien d'écrit
    assert d == dict(equipment_id="RTCH-02", title="RTCH-02 — Error 119: No pressure - brake circuit 1",
                     description="No pressure in brake circuit 1: press RESET, finish the mission, notify maintenance.\n"
                                 "References: P209-ERR119 (p.209)")
    r = agent.resume(r["thread_id"], mt.approve("alice", **d))
    assert r["ticket"]["ticket_id"] == "MD-00001" and r["ticket"]["equipment_id"] == "RTCH-02" and n_tickets() == 1
    assert len(mt.call("get_open_tickets", "alice", equipment_id="RTCH-02")["open_tickets"]) == 1
    assert mt.call("get_open_tickets", "alice", equipment_id="RTCH-01")["open_tickets"] == []
    assert sha(SAN_DB) == san  # base SAN inchangée


def test_ticket_rejete(monkeypatch):
    r = ticket_ask(monkeypatch)
    r = agent.resume(r["thread_id"], None)
    assert "ticket" not in r and n_tickets() == 0


def test_jeton_d_une_machine_refuse_pour_l_autre():
    tok = mt.approve("alice", "RTCH-01", "T", "D")
    for eq in ("RTCH-02", "SAN-LAB-2000"):  # autre machine ; machine d'un autre domaine (hors liste RTCH)
        with pytest.raises(RuntimeError):
            mt.call("create_ticket", "alice", equipment_id=eq, title="T", description="D", approval_token=tok)
    assert n_tickets() == 0
    assert mt.call("create_ticket", "alice", equipment_id="RTCH-01", title="T", description="D",
                   approval_token=tok)["equipment_id"] == "RTCH-01"


def test_ui_rtch(rows, monkeypatch):
    monkeypatch.setenv("OLLAMA_HOST", "127.0.0.1:9")  # port fermé : jamais Ollama
    monkeypatch.setattr(domains, "D", R)  # app.py lit domains.D à chaque exécution
    monkeypatch.setattr(m, "ingest", lambda: 0)
    row = ev_row(rows, "119", 0.9) | dict(display_path="data/images/TM-10-3930-675-10-1/P209-ERR119-display.png")
    hist = dict(document_id="MCP", page=0, element_id="MCP-get_equipment_history", modality="mcp", equipment_id="RTCH-02",
                text="Maintenance history of RTCH-02 (demo registry): INC-R201 on 2026-02-09 ...")
    cit = [m.Citation(document_id=e["document_id"], page=e["page"], element_id=e["element_id"]) for e in (row, hist)]
    res = dict(answer=m.Answer(status="answered", answer="Error 119 twice before.", citations=cit), evidence=[row, hist],
               invalid_ids=[], retries=0, shortcut=False)
    monkeypatch.setattr(agent, "ask", lambda q, **kw: dict(res, thread_id=kw["thread_id"]))
    calls = []
    monkeypatch.setattr(mt, "call", lambda tool, actor, **a: calls.append(a["equipment_id"]) or {"history": [], "open_tickets": []})
    at = AppTest.from_file("app.py", default_timeout=60).run()
    assert not at.exception, at.exception
    next(b for b in at.button if b.label == "Run analysis").click().run()
    assert not at.exception, at.exception
    t = " ".join([x.value for x in at.markdown] + [x.label for x in at.expander])
    assert "SOURCED ANSWER" in t and "Cited error codes" in t and "RÉPONSE" not in t
    assert '<span class="badge amber">119 · Warning - Degraded Operation</span>' in t
    assert "Maintenance service (MCP) · RTCH-02 · `MCP-get_equipment_history`" in t and "page 0" not in t
    imgs = [i for el in at.get("image") for i in el.proto.imgs]  # cellule DISPLAY LAYOUT de la ligne citée
    assert any(i.caption == "Display as shown on the ECS screen" for i in imgs)
    sel = at.selectbox[0]
    assert sel.label == "Equipment" and sel.options == ["RTCH-01", "RTCH-02"]
    sel.set_value("RTCH-02").run()
    next(b for b in at.button if b.label == "Show").click().run()
    assert not at.exception and calls == ["RTCH-02", "RTCH-02"]
