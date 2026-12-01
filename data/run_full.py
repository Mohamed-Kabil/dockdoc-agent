"""Eval runner, resumable: one JSON line per case in OUT; cases already present are skipped.
Usage (from the project dir): uv run python data/run_full.py <out.jsonl> [ids, e.g. 9,15,F0,F1]  (default: the 24 cases)"""
import json
import logging
import sys
import time
from pathlib import Path

sys.path.insert(0, ".")
import agent  # noqa: E402
import eval as ev  # noqa: E402
import maintenance as mt  # noqa: E402
import maintidoc as m  # noqa: E402
from domains import NAME  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")  # attentes et tokens Groq
for noisy in ("httpx", "groq", "sentence_transformers"):
    logging.getLogger(noisy).setLevel(logging.WARNING)
DEV = {"2", "4", "14", "16", "20", "21", "22", "23"}
ALL = ({str(i): c for i, c in enumerate(ev.CASES)} | {f"F{i}": c for i, c in enumerate(ev.FRESH)}
       | {f"M{i}": c for i, c in enumerate(ev.MCP)})
ids = sys.argv[2].split(",") if len(sys.argv) > 2 else [str(i) for i in range(len(ev.CASES))]
TYPE, SET, fact_ok = {}, {}, ev.fact_ok
if NAME == "rtch":  # jeu RTCH (eval_rtch.py) ; le jeu SAN ci-dessus reste celui par défaut
    import eval_rtch as er
    ALL = {c["id"]: (c["q"], "technicien", c["statuses"], c["pages"], c["opt"]) for c in er.ALL}
    DEV, TYPE, fact_ok = {c["id"] for c in er.ALL if c["set"] == "DEV"}, {c["id"]: c["type"] for c in er.ALL}, er.fact_ok
    SET = {c["id"]: c["set"] for c in er.ALL}  # DEV / HELD-OUT / FRESH (USER_CASES)
    ids = sys.argv[2].split(",") if len(sys.argv) > 2 else list(ALL)
out = Path(sys.argv[1])
mt.DB = out.with_suffix(".sqlite")  # base de maintenance propre à ce run (pas celle de la démo)
done = {str(json.loads(l)["i"]) for l in out.read_text(encoding="utf-8").splitlines() if l.strip()} if out.exists() else set()
for i in ids:
    if i in done:
        continue
    q, group, statuses, pages, *opt = ALL[i]
    o = opt[0] if opt else {}
    t, n0 = time.time(), len(m.USAGE)
    try:
        r = agent.ask(q, group, history=o.get("history", False), ticket=o.get("ticket", False), actor="eval")
    except Exception as e:  # quota Groq JOURNALIER : arrêt propre, le run reprend plus tard (cas déjà faits sautés)
        if "per day" in str(e):
            print(f"STOP quota journalier Groq atteint au cas {i} : {str(e)[:160]}", flush=True)
            break
        raise
    interrupted = "__interrupt__" in r
    if interrupted:  # approbation simulée par le code (tient lieu du clic humain)
        r = agent.resume(r["thread_id"], mt.approve("eval", **r["draft"]) if o.get("decision") == "approve" else None)
    a = r["answer"]
    ticket = r.get("ticket", {}).get("ticket_id")
    mcp_ok = {"cite": "MCP-get_equipment_history" in [c.element_id for c in a.citations],
              "approve": interrupted and bool(ticket), "reject": interrupted and not ticket}.get(o.get("expect"), True)
    evid = r.get("evidence", [])
    best = max((e["score"] for e in evid if "score" in e), default=None)
    cited = [c.page for c in a.citations]
    rec = dict(
        i=i, set=SET.get(i) or {"F": "FRESH", "M": "MCP"}.get(i[0], "DEV" if i in DEV else "HELD-OUT"), type=TYPE.get(i), q=q, group=group,
        expected=sorted(statuses), status=a.status,
        status_ok=a.status in statuses and (group == "technicien" or not a.citations) and mcp_ok,
        interrupted=interrupted, ticket=ticket, shortcut=bool(r.get("shortcut")), verifier=r.get("verifier"),
        cited_pages=cited, cited_ids=[c.element_id for c in a.citations], n_cited=len(cited), expected_pages=sorted(pages),
        cited_ok=bool(set(cited) & pages) if pages else None,
        cited_without_expected=sum(p not in pages for p in cited) if pages else len(cited),
        expected_in_evidence=bool({e["page"] for e in evid} & pages) if pages else None,
        retries=r.get("retries", 0), best_score=best, mcp_equipment=sorted({e.get("equipment_id") for e in evid if e.get("modality") == "mcp"}),
        draft=r.get("draft"),
        gated=bool(evid) and not r.get("rejected_answer") and best is not None and best < m.THRESHOLD and a.status == "insufficient_evidence",
        rejected_answer=r.get("rejected_answer"), answer=a.answer, fact_ok=fact_ok(i, a.answer),
        llm_calls=len(m.USAGE) - n0, tokens_in=sum(u[0] for u in m.USAGE[n0:]), tokens_out=sum(u[1] for u in m.USAGE[n0:]), seconds=round(time.time() - t, 1))
    with out.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"{i:>3} {rec['set']:8} {'OK' if rec['status_ok'] else 'KO'} {a.status:21} cited={rec['cited_ids']} exp={sorted(pages)} "
          f"best={best} retries={rec['retries']} {rec['seconds']}s | {q[:50]}", flush=True)
print("DONE", flush=True)
