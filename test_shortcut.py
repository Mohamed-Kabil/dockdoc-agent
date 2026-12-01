"""Raccourci « définition exacte » : un test par condition, avec un code INVENTÉ (ZQ-77, absent du manuel)."""
import io

import pytest
from PIL import Image

import agent
import maintidoc as m
from test_maintidoc import INTENT, fake_vlm

ROW = dict(document_id="doc", page=5, element_id="P05-TAB09-R1", modality="table",
           text="Code: ZQ-77 | Etat: Violet | Signification: code de test inventé", score=0.9)
TXT = dict(document_id="doc", page=3, element_id="P03-TEXT", modality="text", text="autre passage", score=0.8)


@pytest.fixture
def run(monkeypatch):
    def go(q, evidence=(ROW, TXT), **kw):
        calls = []
        monkeypatch.setattr(m, "llm_json", fake_vlm(intent=INTENT))
        monkeypatch.setattr(m, "retrieve", lambda *a, **k: list(evidence))
        monkeypatch.setattr(m, "generate", lambda *a, **k: calls.append(1) or (m.Answer(
            status="answered", answer="vlm", citations=[m.Citation(document_id="doc", page=5, element_id=ROW["element_id"])]), []))
        return agent.ask(q, **kw), bool(calls)
    return go


def test_raccourci_une_ligne(run):
    r, vlm = run("Que signifie ZQ-77 ?")
    a = r["answer"]
    assert not vlm and a.status == "answered" and a.answer_found and a.answer == ROW["text"]
    assert [c.element_id for c in a.citations] == [ROW["element_id"]]


def test_deux_lignes_vlm(run):
    assert run("Que signifie ZQ-77 ?", evidence=(ROW, ROW | {"element_id": "P06-TAB01-R2"}))[1]


def test_photo_vlm(run):
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), "violet").save(buf, "PNG")
    assert run("Que signifie ZQ-77 ?", photo=buf.getvalue())[1]


def test_pas_une_definition_vlm(run):
    assert run("Que faut-il faire après ZQ-77 ?")[1]


def test_autre_equipement_vlm(run):
    assert run("Que signifie ZQ-77 sur la baie XR-9000 ?")[1]
    assert not run("Que signifie ZQ-77 sur le SAN-LAB 2000 ?")[1]  # l'équipement de la couverture reste autorisé
