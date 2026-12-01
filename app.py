"""MaintiDoc — interface Streamlit « mission control », simple façade sur agent.ask() / agent.resume()."""
import html
import os
import sqlite3
import time
import urllib.request
import uuid
from contextlib import closing

import streamlit as st

import agent
import maintenance as mt
import maintidoc as m
from domains import D as DOMAIN

EN = {'RÉPONSE SOURCÉE': 'SOURCED ANSWER',
      'PRÉCISION REQUISE': 'CLARIFICATION NEEDED',
      'PREUVES INSUFFISANTES': 'INSUFFICIENT EVIDENCE',
      'HORS PÉRIMÈTRE': 'OUT OF SCOPE',
      'Texte': 'Text',
      'Ligne de tableau': 'Table row',
      'Figure': 'Figure',
      'OCR': 'OCR',
      'Service maintenance (MCP)': 'Maintenance service (MCP)',
      'hors ligne': 'offline',
      'en ligne': 'online',
      'Garde-fou': 'Guard',
      'refusé par règle': 'refused by rule',
      'franchi': 'passed', "Règle d'alarme": 'Code rule',
      'code demandé': 'code requested', 'machine demandée': 'machine requested',
      'non déclenchée': 'not triggered',
      'Recherche': 'Retrieval',
      'inconnu': 'unknown',
      'éléments': 'items',
      'Gate reranker': 'Reranker gate',
      'contourné : MCP': 'bypassed: MCP',
      'aucun score': 'no score',
      'Raccourci tableau': 'Table shortcut',
      'ligne copiée, sans VLM': 'row copied, no VLM',
      'non applicable': 'not applicable',
      'régén.': 'regen.',
      'non appelé': 'not called',
      'Vérification': 'Check',
      'réponse rejetée': 'answer rejected',
      'vérificateur OK': 'verifier OK',
      'citations OK': 'citations OK',
      'Brouillon': 'Draft',
      'rédigé': 'written',
      'Approbation': 'Approval',
      'en attente': 'pending',
      'rejeté': 'rejected',
      'Indexation du manuel…': 'Indexing the manual…',
      'Aide documentaire : ne pilote aucun équipement, ne garantit aucun diagnostic.': 'Documentation aid: controls no equipment, guarantees no diagnosis.',
      'MODÈLE': 'MODEL',
      'TICKETS OUVERTS': 'OPEN TICKETS',
      '▸ Console de saisie': '▸ Input console',
      'Question du technicien': "Technician's question", "Photo de l'équipement (facultatif)": 'Equipment photo (optional)',
      'Aperçu de la photo': 'Photo preview', "Consulter l'historique": 'Check history',
      'Préparer un ticket': 'Prepare a ticket', "Lancer l'analyse": 'Run analysis',
      'Analyse en cours : recherche, reranking, génération…': 'Analysis running: retrieval, reranking, generation…',
      'Analyse terminée en {:.1f} s': 'Analysis done in {:.1f} s',
      'Dernière analyse : {:.1f} s': 'Last analysis: {:.1f} s',
      '▸ Résultat': '▸ Result', "EN ATTENTE D'UNE REQUÊTE…": 'WAITING FOR A REQUEST…', "Posez une question puis lancez l'analyse.": 'Ask a question, then run the analysis.',
      'Question :': 'Question:',
      '▸ Chemin de décision': '▸ Decision path',
      'SCORE MAX': 'MAX SCORE',
      'seuil': 'threshold',
      'PREUVES': 'EVIDENCE',
      'CITÉES': 'CITED',
      'RÉGÉN.': 'REGEN.',
      '▸ Télémétrie': '▸ Telemetry',
      '▸ Sources citées': '▸ Cited sources',
      'Aucune source citée.': 'No source cited.',
      '(texte non disponible)': '(text not available)',
      '▸ Figures citées': '▸ Cited figures',
      'Autres figures retrouvées': 'Other retrieved figures',
      'Historique et tickets ouverts (lecture seule)': 'History and open tickets (read only)',
      'Afficher': 'Show',
      'Historique des interventions': 'Intervention history',
      'Tickets ouverts': 'Open tickets',
      '⚠ AUTORISATION REQUISE': '⚠ AUTHORIZATION REQUIRED',
      'Équipement :': 'Equipment:', 'Équipement': 'Equipment', "▸ Codes d'erreur cités": '▸ Cited error codes',
      "Affichage tel qu'à l'écran ECS": 'Display as shown on the ECS screen',
      'Titre :': 'Title:', "Rien n'est écrit dans le système de maintenance avant votre approbation.": 'Nothing is written to the maintenance system before your approval.',
      'Approuver': 'Approve',
      'Rejeter': 'Reject',
      '✓ TICKET CRÉÉ': '✓ TICKET CREATED',
      'Brouillon rejeté : aucun ticket créé.': 'Draft rejected: no ticket created.'}


def tr(text):
    """Libellé dans la langue du domaine (français = texte source, inchangé pour le SAN)."""
    return text if DOMAIN["language"] == "fr" else EN.get(text, text)

CSS = """<style>
:root{--bg:#070b14;--panel:rgba(14,22,38,.72);--line:rgba(34,211,238,.28);--cyan:#22d3ee;--amber:#fbbf24;--red:#f87171;
--green:#34d399;--grey:#94a3b8;--text:#e2e8f0;--mono:"JetBrains Mono","Cascadia Code",Consolas,monospace}
#MainMenu,footer,[data-testid="stToolbar"],[data-testid="stDecoration"],.stDeployButton{display:none!important}
header[data-testid="stHeader"]{background:transparent}
.stApp{background:repeating-linear-gradient(0deg,rgba(255,255,255,.017) 0 1px,transparent 1px 3px),
 linear-gradient(rgba(34,211,238,.045) 1px,transparent 1px) 0 0/44px 44px,
 linear-gradient(90deg,rgba(34,211,238,.045) 1px,transparent 1px) 0 0/44px 44px,radial-gradient(ellipse at top,#0d1d38,var(--bg) 62%)}
.mono,code,pre{font-family:var(--mono)!important}
.hdr{border-bottom:1px solid var(--line);padding-bottom:.7rem;margin-bottom:1rem}
.wm{font:700 1.9rem/1.1 var(--mono);letter-spacing:.14em;color:var(--cyan);text-shadow:0 0 14px rgba(34,211,238,.55)}
.wm span{color:var(--grey)} .sub{color:var(--grey);font-size:.85rem;margin:.2rem 0 .6rem}
.strip{display:flex;flex-wrap:wrap;gap:.5rem}
.pill{font:.75rem var(--mono);border:1px solid var(--line);border-radius:999px;padding:.2rem .7rem;background:var(--panel);color:var(--grey)}
.pill b{color:var(--text);font-weight:600} .pill .ko{color:var(--red)}
.dot{display:inline-block;width:.5rem;height:.5rem;border-radius:50%;margin-right:.4rem;background:var(--green);box-shadow:0 0 8px var(--green);animation:pulse 2.4s infinite}
.dot.ko{background:var(--red);box-shadow:0 0 8px var(--red)} .dot.mid{background:var(--cyan);box-shadow:0 0 8px var(--cyan)}
.lbl{font:600 .72rem var(--mono);letter-spacing:.16em;color:var(--cyan);margin:1.1rem 0 .4rem;text-transform:uppercase}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:1rem 1.2rem;backdrop-filter:blur(6px);
 box-shadow:0 0 24px rgba(34,211,238,.07);animation:rise .35s ease both}
.answer{font-size:1.15rem;line-height:1.6;white-space:pre-wrap}
.idle{color:var(--grey);font-family:var(--mono);text-align:center;padding:3rem 1rem}
.badge{display:inline-block;font:700 .8rem var(--mono);letter-spacing:.14em;padding:.35rem .9rem;border-radius:6px;border:1px solid;margin-bottom:.6rem}
.green{color:var(--green);border-color:var(--green);background:rgba(52,211,153,.1)} .amber{color:var(--amber);border-color:var(--amber);background:rgba(251,191,36,.1)}
.red{color:var(--red);border-color:var(--red);background:rgba(248,113,113,.1)} .blue{color:#60a5fa;border-color:#60a5fa;background:rgba(96,165,250,.1)} .grey{color:#cbd5e1;border-color:var(--grey);background:rgba(148,163,184,.1)}
.clarif{border-left:3px solid var(--amber);background:rgba(251,191,36,.08);padding:.7rem 1rem;margin-top:.6rem;border-radius:6px}
.note{font-size:.82rem;color:var(--amber);margin-top:.35rem} .note::before{content:"△ "}
.path{display:flex;list-style:none;padding:0;margin:0;overflow-x:auto;gap:2px}
.path li{flex:1;min-width:86px;padding:.5rem .3rem;text-align:center;position:relative;animation:rise .3s ease both;animation-delay:calc(var(--i)*70ms)}
.path li::before{content:"";position:absolute;top:1.05rem;left:-50%;width:100%;height:2px;background:#1e293b;z-index:0}
.path li:first-child::before{display:none} .path li.on::before,.path li.halt::before{background:var(--cyan);box-shadow:0 0 6px var(--cyan)}
.path .d{position:relative;z-index:1;display:block;margin:0 auto .35rem;width:1.1rem;height:1.1rem;border-radius:50%;border:2px solid #334155;background:var(--bg)}
.path b{display:block;font:600 .68rem var(--mono);color:var(--grey)} .path small{display:block;font-size:.66rem;color:var(--grey);margin-top:.15rem}
.path .on .d{border-color:var(--cyan);background:var(--cyan);box-shadow:0 0 10px var(--cyan)} .path .on b{color:var(--text)}
.path .unk .d{border-style:dashed} .path .halt b{color:var(--text)}
.path .halt .d{width:1.3rem;height:1.3rem;margin-top:-.1rem;border-color:currentColor;background:currentColor;box-shadow:0 0 14px currentColor}
.path .halt.green{color:var(--green)} .path .halt.amber{color:var(--amber)} .path .halt.red{color:var(--red)} .path .halt.grey{color:var(--grey)}
.path li.halt{background:none;border:0}
.tele{display:flex;flex-wrap:wrap;gap:.5rem}.tele div{font:.78rem var(--mono);border:1px solid var(--line);border-radius:6px;padding:.35rem .7rem;background:var(--panel);color:var(--grey)}
.tele b{color:var(--cyan);margin-left:.35rem}
[data-testid="stExpander"] details{border:1px solid var(--line)!important;background:var(--panel);border-radius:8px}
.auth{border:1px solid var(--amber);border-radius:10px;padding:1rem 1.2rem;background:rgba(251,191,36,.06);box-shadow:0 0 22px rgba(251,191,36,.12)}
.auth h4{font:700 .85rem var(--mono);letter-spacing:.18em;color:var(--amber);margin:0 0 .6rem}
.auth pre{background:rgba(0,0,0,.35);border:1px solid #334155;border-radius:6px;padding:.7rem;white-space:pre-wrap;color:var(--text)}
.card{border-radius:10px;padding:1rem 1.2rem;border:1px solid;font-family:var(--mono);animation:rise .35s ease both}
.st-key-approve button{background:#065f46!important;border-color:var(--green)!important;color:#ecfdf5!important}
.st-key-reject button{background:#7f1d1d!important;border-color:var(--red)!important;color:#fef2f2!important}
[data-testid="stBaseButton-primary"]{color:#04111d!important;font-weight:700;box-shadow:0 0 16px rgba(34,211,238,.35)}
@property --s{syntax:"<integer>";inherits:false;initial-value:0}
.timer{font:700 1.4rem var(--mono);color:var(--cyan);counter-reset:s var(--s);animation:tick 3600s linear forwards}
.timer::after{content:"T+ " counter(s) " s"}
@keyframes tick{to{--s:3600}} @keyframes pulse{50%{opacity:.35}} @keyframes rise{from{opacity:0;transform:translateY(4px)}}
@media (prefers-reduced-motion:reduce){.dot,.panel,.card,.path li{animation:none!important}}
</style>"""
BADGE = {k: (c, tr(t)) for k, (c, t) in {"answered": ("green", "RÉPONSE SOURCÉE"), "needs_clarification": ("amber", "PRÉCISION REQUISE"),
         "insufficient_evidence": ("grey", "PREUVES INSUFFISANTES"), "out_of_scope": ("red", "HORS PÉRIMÈTRE")}.items()}
KIND = {k: (i, tr(t)) for k, (i, t) in {"text": ("📄", "Texte"), "table": ("▦", "Ligne de tableau"), "figure": ("🖼️", "Figure"),
        "ocr": ("🔎", "OCR"), "mcp": ("🛰️", "Service maintenance (MCP)")}.items()}
SEVERITY = {"Stop Vehicle Immediately": "red", "Warning - Degraded Operation": "amber", "Information/Maintenance": "blue"}
_host = os.getenv("OLLAMA_HOST", "127.0.0.1:11434")
OLLAMA = _host if "://" in _host else f"http://{_host}"
esc = html.escape


def show(markup):
    st.markdown(markup, unsafe_allow_html=True)


@st.cache_data(ttl=30, show_spinner=False)
def system_status():  # contrôles bon marché, jamais bloquants : None = hors ligne
    s = {}
    try:
        with urllib.request.urlopen(f"{OLLAMA}/api/tags", timeout=1) as u:
            s["ollama"] = u.status == 200
    except Exception:
        s["ollama"] = False
    try:
        s["points"] = m.db().count(m.COLLECTION).count
    except Exception:
        s["points"] = None
    try:  # compteur en lecture seule ; la consultation détaillée passe par MCP (onglet du bas)
        with closing(sqlite3.connect(f"file:{mt.DB}?mode=ro", uri=True, timeout=1)) as c:
            eqs = DOMAIN["equipment_allowlist"]
            s["tickets"] = c.execute(f"SELECT COUNT(*) FROM tickets WHERE equipment_id IN ({','.join('?' * len(eqs))})", eqs).fetchone()[0]
    except Exception:
        s["tickets"] = None
    return s


def pill(label, value, ok=True):
    v = f"<b>{esc(str(value))}</b>" if ok and value is not None else f'<b class="ko">{tr("hors ligne")}</b>'
    return f'<span class="pill"><span class="dot {"" if ok and value is not None else "ko"}"></span>{label} {v}</span>'


def steps(r):
    """(étape, état, note) construits UNIQUEMENT depuis les champs du résultat ; 'unk' = non déterminable."""
    a, ev = r["answer"], r.get("evidence")
    scores = [e["score"] for e in ev or [] if "score" in e]
    best, mcp, vlm = max(scores, default=None), any(e.get("modality") == "mcp" for e in ev or []), "invalid_ids" in r
    out = a.status == "out_of_scope" or r.get("out_of_scope")
    alarm = not out and not vlm and a.answer in (m.ALARM_ANSWER, DOMAIN["equipment_answer"])  # règle : code ou machine
    gate_ok = mcp or (best is not None and best >= m.THRESHOLD)
    rows = [("Garde-fou", "halt red", "refusé par règle") if out else ("Garde-fou", "on", "franchi")]
    rows.append(("Règle d'alarme", "off", "—") if out else ("Règle d'alarme", "halt amber", "code demandé" if a.answer == m.ALARM_ANSWER else "machine demandée") if alarm
                else ("Règle d'alarme", "on", "non déclenchée"))
    reached = not (out or alarm)
    rows.append(("Recherche", "off", "—") if not reached else ("Recherche", "unk", "inconnu") if ev is None
                else ("Recherche", "on", f"{len(ev)} éléments"))
    rows.append(("Gate reranker", "off", "—") if not reached or ev is None else ("Gate reranker", "on", "contourné : MCP") if mcp
                else ("Gate reranker", "on", f"{best:.3f} ≥ {m.THRESHOLD}") if gate_ok
                else ("Gate reranker", "halt grey", "aucun score" if best is None else f"{best:.3f} < {m.THRESHOLD}"))
    rows.append(("Raccourci tableau", "halt green", "ligne copiée, sans VLM") if r.get("shortcut")
                else ("Raccourci tableau", "off", "non applicable" if vlm else "—"))
    rows.append(("VLM", "on", f"{r.get('retries', 0)} régén.") if vlm else ("VLM", "off", "non appelé"))
    v = r.get("verifier") or {}
    rows.append(("Vérification", "off", "—") if not vlm else ("Vérification", "halt grey", "réponse rejetée")
                if r.get("rejected_answer") else ("Vérification", "on", "vérificateur OK" if v else "citations OK"))
    rows.append(("Brouillon", "on", "rédigé") if r.get("draft") else ("Brouillon", "off", "—"))
    t = r.get("ticket")
    rows.append(("Approbation", "halt amber", "en attente") if "__interrupt__" in r else ("Approbation", "halt green", t["ticket_id"])
                if t else ("Approbation", "halt grey", "rejeté") if r.get("draft") else ("Approbation", "off", "—"))
    rows = [(tr(n), s, " ".join(tr(w) for w in note.split(" ")) if note not in EN else tr(note)) for n, s, note in rows]
    if not any(s.startswith("halt") for _, s, _ in rows):  # fin normale : la dernière étape franchie marque l'arrêt
        i = max(i for i, (_, s, _) in enumerate(rows) if s == "on")
        rows[i] = (rows[i][0], f"halt {BADGE[a.status][0]}", rows[i][2])
    return rows


st.set_page_config(page_title=f"MaintiDoc | {DOMAIN['title']}", page_icon="🛰️", layout="wide")
show(CSS)
st.cache_resource(show_spinner=tr("Indexation du manuel…"))(m.ingest)()
ss = st.session_state
ss.setdefault("actor", f"technicien-{uuid.uuid4().hex[:8]}")  # acteur aléatoire par session
sys_ = system_status()
show(f'<div class="hdr"><div class="wm">MAINTIDOC <span>//</span> {esc(DOMAIN["equipment"])}</div><div class="sub">{tr("Aide documentaire : ne pilote aucun équipement, ne garantit aucun diagnostic.")}</div><div class="strip">'
     f'<span class="pill"><span class="dot mid"></span>{tr("MODÈLE")} <b>{esc(m.VLM_MODEL)} · {esc(m.PROVIDER)}</b></span>'
     + pill("OLLAMA", tr("en ligne") if sys_["ollama"] else None) + pill("QDRANT", sys_["points"] is not None and f"{sys_['points']} pts" or None)
     + pill(tr("TICKETS OUVERTS"), sys_["tickets"]) + f'<span class="pill">SESSION <b>{esc(ss.actor)}</b></span></div></div>')

left, right = st.columns([2, 3], gap="large")
with left:
    show(f'<div class="lbl">{tr("▸ Console de saisie")}</div>')
    question = st.text_area(tr("Question du technicien"), DOMAIN["example"], height=120)
    photo = st.file_uploader(tr("Photo de l'équipement (facultatif)"), type=["png", "jpg", "jpeg"])
    if photo:
        st.image(photo, caption=tr("Aperçu de la photo"), width="stretch")
    history, ticket = st.toggle(tr("Consulter l'historique")), st.toggle(tr("Préparer un ticket"))
    key = (question, photo.getvalue() if photo else None, history, ticket)
    if ss.get("key") != key:  # nouvelle question, photo ou option : le brouillon en attente est abandonné
        ss.key = key
        ss.pop("r", None)
    if st.button(tr("Lancer l'analyse"), type="primary", width="stretch") and question.strip():
        ss.thread_id = str(uuid.uuid4())  # nouveau fil à chaque demande
        with st.status(tr("Analyse en cours : recherche, reranking, génération…"), expanded=True) as box:
            show('<div class="timer" role="timer" aria-live="off"></div>')
            t0 = time.perf_counter()
            ss.r = agent.ask(question, photo=photo.getvalue() if photo else None, history=history, ticket=ticket,
                             actor=ss.actor, thread_id=ss.thread_id)
            ss.elapsed = time.perf_counter() - t0
            box.update(label=tr("Analyse terminée en {:.1f} s").format(ss.elapsed), state="complete", expanded=False)
    elif ss.get("r") and "elapsed" in ss:
        st.caption(tr("Dernière analyse : {:.1f} s").format(ss.elapsed))

with right:
    show(f'<div class="lbl">{tr("▸ Résultat")}</div>')
    if not (r := ss.get("r")):
        show(f'<div class="panel idle">{tr("EN ATTENTE D\'UNE REQUÊTE…")}<br><small>{tr("Posez une question puis lancez l\'analyse.")}</small></div>')
    else:
        a, ev = r["answer"], r.get("evidence", [])
        by_id = {e["element_id"]: e for e in ev}
        tone, label = BADGE[a.status]
        body = f'<div class="answer">{esc(a.answer)}</div>'
        if a.clarification_question:
            body += f'<div class="clarif"><b>{tr("Question :")}</b> {esc(a.clarification_question)}</div>'
        body += "".join(f'<div class="note">{esc(u)}</div>' for u in a.uncertainties)
        show(f'<span class="badge {tone}">{label}</span><div class="panel">{body}</div>')
        if code_rows := [by_id[c.element_id] for c in a.citations if by_id.get(c.element_id, {}).get("code")]:
            show(f'<div class="lbl">{tr("▸ Codes d'erreur cités")}</div>')  # gravité + cellule DISPLAY LAYOUT du manuel
            for e in code_rows:
                show(f'<span class="badge {SEVERITY.get(e.get("severity"), "grey")}">{esc(e["code"])} · {esc(e.get("severity") or "?")}</span>')
                if e.get("display_path"):
                    st.image(e["display_path"], caption=tr("Affichage tel qu'à l'écran ECS"), width=420)

        show(f'<div class="lbl">{tr("▸ Chemin de décision")}</div><ol class="path" aria-label="{tr("▸ Chemin de décision")[2:]}">' + "".join(
            f'<li class="{s}" style="--i:{i}"><span class="d"></span><b>{esc(n)}</b><small>{esc(note)}</small></li>'
            for i, (n, s, note) in enumerate(steps(r))) + "</ol>")

        best = max((e["score"] for e in ev if "score" in e), default=None)
        tele = [("T+", f"{ss.elapsed:.1f} s" if "elapsed" in ss else "—"),
                (tr("SCORE MAX"), "—" if best is None else f"{best:.3f} / {tr('seuil')} {m.THRESHOLD}"),
                (tr("PREUVES"), len(ev)), (tr("CITÉES"), len(a.citations)), (tr("RÉGÉN."), r.get("retries", 0))]
        show(f'<div class="lbl">{tr("▸ Télémétrie")}</div><div class="tele">'
             + "".join(f"<div>{k}<b>{esc(str(v))}</b></div>" for k, v in tele) + "</div>")

        show(f'<div class="lbl">{tr("▸ Sources citées")}</div>')
        if not a.citations:
            st.caption(tr("Aucune source citée."))
        for c in a.citations:
            e = by_id.get(c.element_id, {})
            kind = e.get("modality") or ("mcp" if c.document_id == "MCP" else "text")
            icon, name = KIND.get(kind, ("📄", kind))
            where = f" · {e['equipment_id']}" if e.get("equipment_id") else "" if kind == "mcp" else f" · page {c.page}"
            with st.expander(f"{icon} {name}{where} · `{c.element_id}`"):
                if e.get("image_path"):
                    st.image(e["image_path"], width=320)
                st.code(e.get("text") or e.get("ocr_text") or tr("(texte non disponible)"),
                        language="json" if kind == "mcp" and (e.get("text") or "").startswith("{") else None, wrap_lines=True)

        cited = {by_id[c.element_id].get("figure_id") or c.element_id for c in a.citations if c.element_id in by_id}
        figs = [e for e in ev if e["modality"] == "figure"]
        if shown := [e for e in figs if e["figure_id"] in cited]:
            show(f'<div class="lbl">{tr("▸ Figures citées")}</div>')
            st.image([e["image_path"] for e in shown], caption=[f"{e['figure_id']} · page {e['page']}" for e in shown], width=420)
        if other := [e for e in figs if e["figure_id"] not in cited]:
            with st.expander(tr("Autres figures retrouvées")):
                st.image([e["image_path"] for e in other], caption=[f"{e['figure_id']} · page {e['page']}" for e in other], width=300)

        if "__interrupt__" in r:  # brouillon en attente de la décision humaine
            d = r["__interrupt__"][0].value
            show(f'<div class="lbl">▸ Ticket</div><div class="auth"><h4>{tr("⚠ AUTORISATION REQUISE")}</h4>'
                 f'<div>{tr("Équipement :")} <code>{esc(d["equipment_id"])}</code></div><div>{tr("Titre :")} <b>{esc(d["title"])}</b></div>'
                 f'<pre>{esc(d["description"])}</pre><small>{tr("Rien n\'est écrit dans le système de maintenance avant votre approbation.")}'
                 f'</small></div>')
            b1, b2 = st.columns(2)
            if b1.button(tr("Approuver"), key="approve", width="stretch"):
                ss.r = agent.resume(r["thread_id"], mt.approve(ss.actor, **d))  # jeton créé par CE clic, jamais par le modèle
                system_status.clear()
                st.rerun()
            if b2.button(tr("Rejeter"), key="reject", width="stretch"):
                ss.r = agent.resume(r["thread_id"], None)
                st.rerun()
        elif t := r.get("ticket"):
            show(f'<div class="lbl">▸ Ticket</div><div class="card green">{tr("✓ TICKET CRÉÉ")} <b>{esc(t["ticket_id"])}</b>'
                 f'<br><small>{esc(t["title"])}</small></div>')
        elif r.get("draft"):
            show(f'<div class="lbl">▸ Ticket</div><div class="card grey">{tr("Brouillon rejeté : aucun ticket créé.")}</div>')

with st.expander(tr("Historique et tickets ouverts (lecture seule)")):
    eqs = DOMAIN["equipment_allowlist"]  # plusieurs machines (RTCH) : sélecteur ; une seule (SAN) : inchangé
    eq = st.selectbox(tr("Équipement"), eqs) if len(eqs) > 1 else mt.EQUIPMENT
    if st.button(tr("Afficher")):  # à la demande : chaque appel lance le serveur MCP
        h1, h2 = st.tabs([tr("Historique des interventions"), tr("Tickets ouverts")])
        h1.dataframe(mt.call("get_equipment_history", ss.actor, equipment_id=eq)["history"], hide_index=True)
        h2.dataframe(mt.call("get_open_tickets", ss.actor, equipment_id=eq)["open_tickets"], hide_index=True)
