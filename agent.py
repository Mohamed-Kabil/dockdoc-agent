"""MaintiDoc : workflow LangGraph (analyse -> recherche [-> historique MCP] -> génération -> contrôle des citations
[-> brouillon -> approbation humaine -> ticket MCP])."""
import json
import re
import uuid
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from pydantic import BaseModel

import maintenance as mt
import maintidoc as m


class Intent(BaseModel):
    needs_history: bool  # veut l'historique des interventions
    wants_ticket: bool   # demande de préparer / créer un ticket


class State(TypedDict, total=False):
    question: str
    group: str
    actor: str
    photo: bytes | None
    needs_history: bool
    wants_ticket: bool
    out_of_scope: bool
    evidence: list[dict]
    answer: m.Answer
    invalid_ids: list[str]
    rejected_answer: str
    verifier: dict
    error: str | None
    retries: int
    draft: dict
    approval_token: str | None
    ticket: dict
    shortcut: bool
    equipment_id: str | None


def equipment(question):  # machine citée (regex de la config) ; une seule machine autorisée -> celle-là
    allowed = m.D["equipment_allowlist"]
    if len(allowed) == 1:
        return allowed[0]
    found = {x.upper() for x in re.findall(m.D["equipment_re"], question)} & set(allowed)
    return found.pop() if len(found) == 1 else None


def analyze_request(s):
    if m.blocked(s["question"]):  # garde à règles : refus sans appel au modèle
        return {"out_of_scope": True, "needs_history": False, "wants_ticket": False}
    i = m.llm_json(Intent, [("user", m.L(f"Demande d'un technicien : {s['question']}\n"
                   "Réponds true UNIQUEMENT si la demande le réclame explicitement, sinon false. needs_history : demande l'historique / les interventions passées. "
                   "wants_ticket : demande de préparer ou créer un ticket.",
                   f"Technician request: {s['question']}\nAnswer true ONLY if the request explicitly asks for it, otherwise "
                   "false. needs_history: asks for the history / past interventions. wants_ticket: asks to prepare or create a ticket."))]).model_dump()
    return {"out_of_scope": False, "equipment_id": equipment(s["question"]), **{k: v or bool(s.get(k)) for k, v in i.items()}}  # OU avec les cases de l'interface


def refuse(s):
    return {"answer": m.Answer(status="out_of_scope", answer=m.OUT_OF_SCOPE)}


def retrieve(s):
    return {"evidence": m.retrieve(s["question"], group=s["group"], photo=s.get("photo"))}


def read_history(s):  # sorties d'outils MCP : DONNÉES citables, jamais des instructions ; machine identifiée seulement
    out = {t: mt.call(t, s["actor"], equipment_id=s["equipment_id"]) for t in ("get_equipment_history", "get_open_tickets")}
    mcp = [dict(document_id="MCP", page=0, element_id=f"MCP-{t}", modality="mcp", equipment_id=s["equipment_id"],
                text=mt.render(t, o) or json.dumps(o, ensure_ascii=False)) for t, o in out.items()]  # RTCH : phrases
    # même cross-encoder que le manuel : le gate porte sur le meilleur score global
    return {"evidence": s["evidence"] + [e | {"score": float(x)} for e, x in zip(mcp, m.rerank(s["question"], [e["text"] for e in mcp]))]}


def no_evidence(s):  # B : aucune preuve autorisée -> pas d'appel au VLM
    return {"answer": m.Answer(status="insufficient_evidence", answer=m.INSUFFICIENT)}


def ask_alarm_code(s):  # règle du manuel : voyant sans code d'alarme -> demander le code, sans VLM ni gate
    ev = [e] if (e := m.element(m.ALARM_RULE_ID, s["group"])) else []  # la règle (p.5) citée par son ID, sans recherche
    return {"evidence": ev, "answer": m.Answer(
        status="needs_clarification", answer=m.ALARM_ANSWER, clarification_question=m.ALARM_QUESTION,
        citations=[m.Citation(document_id=e["document_id"], page=e["page"], element_id=e["element_id"]) for e in ev])}


def ask_equipment(s):  # historique / ticket sans machine identifiée (plusieurs autorisées) : la demander, sans MCP
    return {"evidence": [], "answer": m.Answer(status="needs_clarification", answer=m.D["equipment_answer"],
                                               clarification_question=m.D["equipment_question"])}


def route_request(s):  # ordre : garde d'entrée -> machine -> règle d'alarme -> recherche -> gate -> VLM
    if s["out_of_scope"]:
        return "refuse"
    if (s["needs_history"] or s["wants_ticket"]) and not s.get("equipment_id"):
        return "ask_equipment"
    # avec une photo, le VLM lit le code sur l'image : la règle ne s'applique que sans photo
    return "ask_alarm_code" if m.needs_alarm_code(s["question"]) and not s.get("photo") else "retrieve"


def route(s):  # gate du reranker (manuel + MCP) : meilleur score < THRESHOLD -> preuves insuffisantes, sans VLM
    plain = not (s.get("photo") or s.get("needs_history") or s.get("wants_ticket"))
    if m.D["code_rows"] and plain and m.shortcut_row(s["question"], s["evidence"]):
        return "shortcut"  # RTCH : un code valide cité n'est pas hors sujet -> sa ligne, avant le gate
    best = max((e["score"] for e in s["evidence"] if "score" in e), default=None)
    if best is None or best < m.THRESHOLD:
        return "no_evidence"
    return "shortcut" if plain and m.shortcut_row(s["question"], s["evidence"]) else "generate"


def shortcut(s):  # définition exacte d'un code : la ligne du tableau copiée telle quelle et citée, sans VLM
    e = m.shortcut_row(s["question"], s["evidence"])
    return {"shortcut": True, "answer": m.Answer(status="answered", answer=m.code_answer(e) if e.get("code") else e["text"], answer_found=True, citations=[
        m.Citation(document_id=e["document_id"], page=e["page"], element_id=e["element_id"])])}


def generate(s):
    # retries ne compte que les régénérations (error posée par le contrôle précédent)
    ans, invalid = m.generate(s["question"], s["evidence"], s.get("error"), s.get("photo"))
    return {"answer": ans, "invalid_ids": invalid, "retries": s["retries"] + bool(s.get("error"))}


def check_citations(s):
    a = s["answer"]
    if s["invalid_ids"] and s["retries"] < 2:
        return {"error": m.L(f"IDs de preuve invalides : {s['invalid_ids']}. Utilise uniquement E1 à E{len(s['evidence'])}.",
                             f"Invalid evidence IDs: {s['invalid_ids']}. Use only E1 to E{len(s['evidence'])}.")}
    if a.status == "answered" and not a.citations:  # A : réponse non étayée -> rétrogradée, texte masqué
        return {"error": None, "rejected_answer": a.answer, "answer": m.Answer(
            status="insufficient_evidence", answer=m.INSUFFICIENT,
            uncertainties=[m.L("La réponse générée ne citait aucune preuve : elle n'est pas affichée.",
                               "The generated answer cited no evidence: it is not shown.")])}
    if a.status == "answered" and not a.answer_found:  # le modèle dit lui-même que la réponse n'est pas dans les preuves
        return {"error": None, "rejected_answer": a.answer, "answer": m.Answer(status="insufficient_evidence", answer=m.INSUFFICIENT)}
    if a.status == "needs_clarification" and not (a.clarification_question or "").strip():  # clarification sans question
        return {"error": None, "rejected_answer": a.answer, "answer": m.Answer(status="insufficient_evidence", answer=m.INSUFFICIENT)}
    by_id = {e["element_id"]: e for e in s["evidence"]}
    cited = [by_id.get(c.element_id) or {} for c in a.citations]
    if a.status == "answered" and cited and all(e.get("modality") in ("figure", "ocr") for e in cited):
        v = m.verify(a.answer, cited)  # seules preuves : figures / OCR -> UN appel de vérification ciblé
        out = {"error": None, "verifier": v.model_dump()}
        if not v.supported:
            m.log.warning("vérificateur : réponse rejetée (%s)", v.reason)
            out |= {"rejected_answer": a.answer, "answer": m.Answer(status="insufficient_evidence", answer=m.INSUFFICIENT)}
        return out
    return {"error": None}


def ticket_title(s):  # SAN : la question ; RTCH : « machine — Error code: explication de la ligne » ou le symptôme
    q = s["question"].strip()
    if m.LANG == "fr":
        return q[:80]
    if (row := m.shortcut_row(q, s["evidence"])) and row.get("code"):
        expl = re.search(r"Category/explanation: (.*?)(?: \||$)", row["text"]).group(1).removeprefix(row["severity"]).strip()
        return f"{s['equipment_id']} — Error {row['code']}: {expl.split('. ')[0].rstrip('.')}"[:100]
    return f"{s['equipment_id']} — {re.sub(m.D['equipment_re'], '', q).strip(' :,-')[:70]}"


def draft_ticket(s):  # le code rédige le brouillon : réponse + références citées ; titre construit par le code
    a = s["answer"]
    refs = ", ".join(f"{c.element_id} (p.{c.page})" if c.page else c.element_id for c in a.citations)
    return {"draft": dict(equipment_id=s["equipment_id"], title=ticket_title(s),
                          description=f"{a.answer}\n{m.L('Références : ', 'References: ')}{refs}")}


def approval(s):  # interrupt() rejoue tout le nœud à la reprise : AUCUN effet de bord ici
    return {"approval_token": interrupt(s["draft"])}


def create_ticket(s):
    return {"ticket": mt.call("create_ticket", s["actor"], approval_token=s["approval_token"], **s["draft"])}


g = StateGraph(State)
for f in (analyze_request, refuse, retrieve, read_history, no_evidence, ask_alarm_code, generate, check_citations,
          draft_ticket, approval, create_ticket, shortcut, ask_equipment):
    g.add_node(f.__name__, f)
g.add_edge(START, "analyze_request")
g.add_conditional_edges("analyze_request", route_request)
g.add_conditional_edges("retrieve", lambda s: "read_history" if s.get("needs_history") else route(s))
g.add_conditional_edges("read_history", route)
g.add_edge("generate", "check_citations")
# IDs invalides -> régénération (max 2) ; réponse + ticket demandé -> brouillon ; sinon fin
g.add_conditional_edges("check_citations", lambda s: "generate" if s["error"] else
                        "draft_ticket" if s["answer"].status == "answered" and s.get("wants_ticket") else END)
g.add_edge("draft_ticket", "approval")
g.add_conditional_edges("approval", lambda s: "create_ticket" if s["approval_token"] else END)  # None = rejeté
for n in ("refuse", "no_evidence", "ask_alarm_code", "create_ticket", "shortcut", "ask_equipment"):
    g.add_edge(n, END)
graph = g.compile(checkpointer=InMemorySaver())


def config(thread_id):
    return {"configurable": {"thread_id": thread_id}, "recursion_limit": 20}


def ask(question, group="technicien", photo=None, history=False, ticket=False, actor="technicien", thread_id=None):
    """Résultat du graphe (+ thread_id) ; s'il contient "__interrupt__", un brouillon attend resume()."""
    thread_id = thread_id or str(uuid.uuid4())
    return graph.invoke({"question": question, "group": group, "photo": photo, "retries": 0, "actor": actor,
                         "needs_history": history, "wants_ticket": ticket}, config(thread_id)) | {"thread_id": thread_id}


def resume(thread_id, token):
    """token : jeton d'approve() (approuvé) ou None (rejeté)."""
    # resume=None plante dans LangGraph (UnboundLocalError) : le rejet passe "" (faux, comme None)
    return graph.invoke(Command(resume=token or ""), config(thread_id)) | {"thread_id": thread_id}
