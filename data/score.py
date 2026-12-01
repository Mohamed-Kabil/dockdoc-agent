"""Rescore hors ligne (aucun appel modèle) des runs JSONL avec les attentes ACTUELLES d'eval.py (statuts, pages, faits).
Usage : uv run python data/score.py <run1.jsonl> [<run2.jsonl> ...]"""
import json
import statistics
import sys

sys.path.insert(0, ".")
import eval as ev  # noqa: E402

ALL = ({str(i): c for i, c in enumerate(ev.CASES)} | {f"F{i}": c for i, c in enumerate(ev.FRESH)}
       | {f"M{i}": c for i, c in enumerate(ev.MCP)})
ALARM = "La signification d'un voyant dépend"


def rescore(r):
    _, group, statuses, pages, *_ = ALL[r["i"]]
    if r["set"] != "MCP":  # MCP : status_ok dépend aussi du ticket / de l'interruption, gardé tel quel
        r["status_ok"] = r["status"] in statuses and (group == "technicien" or not r["cited_pages"])
    r["cited_ok"] = bool(set(r["cited_pages"]) & pages) if pages else None
    r["cited_without_expected"] = sum(p not in pages for p in r["cited_pages"]) if pages else len(r["cited_pages"])
    r["expected_pages"] = sorted(pages)
    r["fact_ok"] = ev.fact_ok(r["i"], r["answer"])
    return r


def rule(r):  # décidé sans réponse du VLM : raccourci, règle d'alarme, garde regex, aucune preuve, gate
    return (r["shortcut"] or r["gated"] or r["status"] == "out_of_scope" or r["answer"].startswith(ALARM)
            or (r["best_score"] is None and r["status"] == "insufficient_evidence" and not r["rejected_answer"] and r["set"] != "MCP"))


def stats(path):
    R = [rescore(json.loads(l)) for l in open(path, encoding="utf-8") if l.strip()]
    ok = lambda rs, k="status_ok": f"{sum(bool(r[k]) for r in rs)}/{len(rs)}"
    c24 = [r for r in R if r["set"] in ("DEV", "HELD-OUT")]
    ans = [r for r in R if r["status"] == "answered" and r["n_cited"]]
    wp = [r for r in ans if r["expected_pages"]]
    t, tv = [r["seconds"] for r in R], [r["seconds"] for r in R if not rule(r)]
    return {
        "Overall (31)": ok(R), "24 cases": ok(c24),
        "Rule-decided (of the 24)": ok([r for r in c24 if rule(r)]), "VLM-dependent (of the 24)": ok([r for r in c24 if not rule(r)]),
        "FRESH (F0–F3)": ok([r for r in R if r["set"] == "FRESH"]), "MCP (M0–M2)": ok([r for r in R if r["set"] == "MCP"]),
        "Cited page correct": ok([r for r in R if r["cited_ok"] is not None], "cited_ok"),
        "**fact_ok** (cases with expected facts)": ok([r for r in R if r["fact_ok"] is not None], "fact_ok"),
        "Citation padding: average items per answered case": f"{statistics.mean(r['n_cited'] for r in ans):.2f}",
        "Citation padding: off-page items": f"{sum(r['cited_without_expected'] for r in wp)}/{sum(r['n_cited'] for r in wp)}",
        "Time per case, average / median": f"{statistics.mean(t):.1f} s / {statistics.median(t):.1f} s",
        "Time per VLM-dependent case, average / median": f"{statistics.mean(tv):.1f} s / {statistics.median(tv):.1f} s",
        "Shortcuts / verifier calls (rejections)": f"{sum(r['shortcut'] for r in R)} / {sum(bool(r['verifier']) for r in R)} "
                                                 f"({sum(bool(r['verifier']) and not r['verifier']['supported'] for r in R)})",
        "Status KO": ", ".join(r["i"] for r in R if not r["status_ok"]) or "none",
        "fact KO": ", ".join(r["i"] for r in R if r["fact_ok"] is False) or "none",
    }, R


if __name__ == "__main__":
    runs = [stats(p) for p in sys.argv[1:]]
    print("| Metric | " + " | ".join(sys.argv[1:]) + " |\n|---|" + "---|" * len(runs))
    for k in runs[0][0]:
        print(f"| {k} | " + " | ".join(s[k] for s, _ in runs) + " |")
    for p, (_, R) in zip(sys.argv[1:], runs):
        print(f"\n{p}")
        for r in R:
            if r["fact_ok"] is not None:
                print(f"  {r['i']:>3} fact={'OK' if r['fact_ok'] else 'KO'} {r['status']:21} | {r['answer'][:120]}".replace("\n", " "))
