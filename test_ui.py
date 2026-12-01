"""Test de l'interface sans Ollama : agent.ask / agent.resume / mt.call / mt.approve remplacés par des faux."""
from types import SimpleNamespace

from streamlit.testing.v1 import AppTest

import agent
import maintenance as mt
import maintidoc as m

IMG = "data/images/Manuel_Maintenance_SAN_Projet_Integrateur/P0{}-IMG01.png"
EV = [dict(document_id="M", page=4, element_id="P04-TAB01-R1", modality="table", text="Code: AL-01 | Sens: x", score=0.9),
      dict(document_id="MCP", page=0, element_id="MCP-get_open_tickets", modality="mcp", text='{"open_tickets": []}'),
      dict(document_id="M", page=2, element_id="P02-IMG01", modality="figure", figure_id="P02-IMG01", image_path=IMG.format(2)),
      dict(document_id="M", page=3, element_id="P03-IMG01", modality="figure", figure_id="P03-IMG01", image_path=IMG.format(3))]
CIT = [m.Citation(document_id=e["document_id"], page=e["page"], element_id=e["element_id"]) for e in EV[:3]]
DRAFT = dict(equipment_id="SAN-LAB-2000", title="Voyant", description="Desc\nRéférences : P04-TAB01-R1 (p.4)")
ANS = m.Answer(status="answered", answer="Réponse sourcée.", citations=CIT[:1])
CASES = {
    "answered": dict(answer=m.Answer(status="answered", answer="Ok", citations=CIT, uncertainties=["doute"]),
                     evidence=EV, invalid_ids=[], retries=1, needs_history=True),
    "clarif": dict(answer=m.Answer(status="needs_clarification", answer=m.ALARM_ANSWER, clarification_question=m.ALARM_QUESTION),
                   evidence=[]),
    "gated": dict(answer=m.Answer(status="insufficient_evidence", answer=m.INSUFFICIENT), evidence=[EV[0] | {"score": 0.01}]),
    "oos": dict(answer=m.Answer(status="out_of_scope", answer=m.OUT_OF_SCOPE), out_of_scope=True),
    "draft": dict(answer=ANS, evidence=EV[:1], invalid_ids=[], retries=0, draft=DRAFT,
                  __interrupt__=[SimpleNamespace(value=DRAFT)]),
}


def text(at):
    return " ".join([x.value for x in at.markdown] + [x.label for x in at.expander])


def test_ui(monkeypatch):
    monkeypatch.setenv("OLLAMA_HOST", "127.0.0.1:9")  # port fermé : jamais Ollama
    monkeypatch.setattr(m, "ingest", lambda: 0)
    case, calls = {}, []
    monkeypatch.setattr(agent, "ask", lambda q, **kw: dict(CASES[case["k"]], thread_id=kw["thread_id"]))
    monkeypatch.setattr(mt, "approve", lambda actor, **d: calls.append("approve") or "tok")
    monkeypatch.setattr(agent, "resume", lambda tid, tok: calls.append(tok) or (
        {k: v for k, v in CASES["draft"].items() if k != "__interrupt__"} | {"approval_token": tok or ""}
        | ({"ticket": dict(ticket_id="MD-00042", title="Voyant")} if tok else {})))
    monkeypatch.setattr(mt, "call", lambda tool, actor, **a: {"history": [{"ticket": "INC-1"}], "open_tickets": []})
    at = AppTest.from_file("app.py", default_timeout=60).run()
    assert not at.exception and "MAINTIDOC" in text(at)
    go = lambda: next(b for b in at.button if b.label == "Lancer l'analyse").click().run()
    for k, badge in [("answered", "RÉPONSE SOURCÉE"), ("clarif", "PRÉCISION REQUISE"),
                     ("gated", "PREUVES INSUFFISANTES"), ("oos", "HORS PÉRIMÈTRE")]:
        case["k"] = k
        go()
        assert not at.exception, at.exception
        assert badge in text(at), k
    case["k"] = "answered"
    go()
    t = text(at)
    assert "Service maintenance (MCP) · `MCP-get_open_tickets`" in t and "page 0" not in t
    assert "Autres figures retrouvées" in t and "Figures citées" in t and "contourné : MCP" in t
    case["k"] = "draft"
    go()
    assert "AUTORISATION REQUISE" in text(at) and calls == []  # aucun jeton avant le clic
    at.button(key="approve").click().run()
    assert calls == ["approve", "tok"] and "MD-00042" in text(at) and not at.exception
    go()
    at.button(key="reject").click().run()
    assert calls[-1] is None and "aucun ticket créé" in text(at) and not at.exception
    go()
    at.text_area[0].input("Autre question").run()  # nouvelle question : le brouillon est abandonné
    assert "AUTORISATION REQUISE" not in text(at) and "EN ATTENTE" in text(at)
    next(b for b in at.button if b.label == "Afficher").click().run()
    assert not at.exception and len(at.dataframe) == 2
