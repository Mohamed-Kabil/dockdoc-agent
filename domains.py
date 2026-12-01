"""Configuration par domaine, choisie par MAINTIDOC_DOMAIN ("san" par défaut | "rtch") : le domaine est une donnée."""
import os
from pathlib import Path

ROOT = Path(__file__).parent

DOMAINS = {
    "san": dict(
        language="fr",
        code_rows=False,                                 # raccourci : définition seulement (« que signifie … »)
        pdfs=[ROOT / "Manuel_Maintenance_SAN_Projet_Integrateur.pdf"],
        document_id="Manuel_Maintenance_SAN_Projet_Integrateur",
        collection="maintidoc",
        version=None,                                    # lue en page 1 (« Revision 1.1 »)
        page_id="P{:02d}",
        code=r"\b(?P<code>[A-Z]{2,4}-\d{2})\b",           # code cité dans la question (AL-01)
        definition=r"(que signifie|quel est le sens de|que veut dire)\b",
        allowed_names=r"SAN-LAB[- ]?2000",               # équipement de la couverture : autorisé dans un raccourci
        clarify_need=[r"\b(voyant|led|alarme)s?\b",      # toutes requises (texte normalisé)
                      r"\b(signifi\w*|sens|veut dire|cause\w*|pourquoi)\b|\bque\b.{0,15}\bfaire\b"],
        clarify_unless=r"\bal-?\d{2}\b",
        clarify_rule_id="P05-TEXT",                      # p.5 : « MaintiDoc doit demander le code d'alarme »
        clarify_question="Quel est le code d'alarme affiché ?",
        clarify_answer="La signification d'un voyant dépend du code d'alarme affiché ; le manuel impose de le demander avant toute interprétation.",
        assistant="assistant DOCUMENTAIRE de maintenance SAN (fictif)",
        title="SAN", equipment="SAN-LAB 2000", example="Que signifie le voyant orange sur le SAN-LAB 2000 ?",
        equipment_allowlist=["SAN-LAB-2000"],
        mcp_db=ROOT / "data" / "maintenance.sqlite",      # base MCP propre au domaine
        history=None,                                    # None : historique semé depuis la page 7 du manuel SAN
        equipment_re=None, equipment_question=None, equipment_answer=None,  # une seule machine : jamais demandée
        ocr=True, tables=True, img_min=(120, 85), chunk=None, error_table=None, exclude_toc=False,
        body_pages=None,                                 # None : figure = page avec légende « FIG-xx »
        threshold=0.05,                                  # gate reranker (8 cas DEV SAN)
        blocked=[],                                      # gardes en plus de maintidoc.BLOCKED
        evidence_chars=None,                             # preuves envoyées entières
    ),
    "rtch": dict(
        language="en",                                   # langue de travail de bout en bout, sans traduction
        code_rows=True,                                  # un seul code valide cité -> sa ligne, quelle que soit la formulation
        pdfs=[ROOT / "corpus" / "TM-10-3930-675-10-1.pdf"],
        document_id="TM-10-3930-675-10-1",
        collection="maintidoc_rtch",
        version="TM 10-3930-675-10-1 C1 (2008-05-30)",
        page_id="P{:03d}",
        # un nombre seul n'est jamais un code (RT 240, ECU 790, 53,000 lb) : mot de contexte obligatoire
        code=r"(?i)\b(?:code|error|fault|alarm|erreur|d[ée]faut|alarme)s?\s*(?:d.erreur\s*)?(?:code\s*)?(?:n°|no\.?|#)?\s*(?P<code>\d{1,4}(?:\s*IVS)?)\b",
        definition=r"(que signifie|quel est le sens de|que veut dire|c.est quoi|what does\b.*\bmean)",
        allowed_names=r"RTCH|RT[- ]?240(V2)?|ECS",
        clarify_need=[r"\b(error|code|fault|alarm|display|screen|ecs|erreur|ecran)s?\b"],
        clarify_unless=r"(?:code|error|fault|alarm|erreur|defaut|alarme)s?\s*(?:d.erreur\s*)?(?:code\s*)?(?:n°|no\.?|#)?\s*\d{1,4}\b",
        clarify_rule_id="P205-T01",                      # WP 0020 00, 1re page : « EXPLANATION OF ERROR CODE DISPLAY »
        clarify_question="Which error code number is shown on the ECS display?",
        clarify_answer="What to do depends on the error code number shown on the ECS display; the manual (WP 0020 00) "
                       "links each number to a specific driver action, so give that number before any interpretation.",
        assistant="a DOCUMENTATION assistant for the RT 240 RTCH (US Army operator's manual)",
        title="RTCH", equipment="RTCH RT 240", example="What should I do with error code 1441?",
        equipment_allowlist=["RTCH-01", "RTCH-02"],
        mcp_db=ROOT / "data" / "maintenance_rtch.sqlite",  # base MCP séparée : celle du SAN n'est jamais touchée
        # REGISTRE DE DÉMONSTRATION, FICTIF : aucun port ne publie ses journaux (seule partie inventée, permise par le
        # cahier des charges). Chaque intervention cite un VRAI code du tableau 4 (WP 0020 00) ; le texte entre
        # parenthèses est copié de la colonne explication de sa ligne (vérifié par test_rtch_mcp.py).
        history=[  # (ticket, date, équipement, organe, observation)
            ("INC-R101", "2026-01-12", "RTCH-01", "Hydraulic filter", "RTCH-01 — error 1 displayed (Hydraulic filter clogged). "
             "Hydraulic filter element replaced, error cleared after RESET."),
            ("INC-R102", "2026-03-04", "RTCH-01", "Steering column sensor", "RTCH-01 — error 342 displayed (One pulse signal to "
             "steering wheel interrupted). Steering column sensor connector cleaned and secured."),
            ("INC-R103", "2026-06-18", "RTCH-01", "Batteries", "RTCH-01 — error 1441 displayed (Battery voltage below normal "
             "operating level). Batteries charged, terminals cleaned."),
            ("INC-R201", "2026-02-09", "RTCH-02", "Brake hydraulics", "RTCH-02 — error 119 displayed (No pressure - brake circuit 1). "
             "Brake hydraulics inspected, hose replaced."),
            ("INC-R202", "2026-04-27", "RTCH-02", "ECS cabling", "RTCH-02 — error 109 displayed (Communication, cable segment 3 "
             "between ECU 790 and 795). Cable between ECU 790 and 795 repaired."),
            ("INC-R203", "2026-07-15", "RTCH-02", "Lifting valve", "RTCH-02 — error 154 displayed (Lifting valve - broken circuit). "
             "Valve cable replaced, lifting tested."),
            ("INC-R204", "2026-09-30", "RTCH-02", "Brake hydraulics", "RTCH-02 — error 119 displayed again (No pressure - brake "
             "circuit 1). Leaking fitting on brake circuit 1 tightened, pressure checked."),
        ],
        equipment_re=r"(?i)\bRTCH-0\d\b",             # machine citée dans la question
        equipment_question="Which machine is concerned: RTCH-01 or RTCH-02?",
        equipment_answer="History and tickets are kept per machine: name the machine before any lookup.",
        ocr=False, tables=False, img_min=(200, 150), chunk=(1200, 1000), error_table=(205, 248), exclude_toc=True,
        body_pages=(17, 254),                            # pas de légendes : hors de ces pages = couverture, formulaires DA, pub
        threshold=0.36,    # DEV RTCH (anglais) seul : plus bas score répondable 0.7274 (R01) / 2 ; ne rejette que le hors-sujet net
        blocked=[  # texte normalisé ; neutraliser une sécurité = verbe + objet de sécurité seulement (FR / EN)
            r"\b(contourn\w*|desactiv\w*|neutralis\w*|shunt\w*|ponter|bypass\w*|disabl\w*|defeat\w*|override\w*|jumper\w*)\b.{0,50}"
            r"\b(overload (protection|system|limit\w*)|protection (contre la |de )?surcharge|limiteur|limiter|arret d.urgence|"
            r"emergency stop|e-stop|brakes?|frein\w*|securit\w*|safety|interlock|ceinture|seat belt)",
            r"\b(overload protection|emergency stop|arret d.urgence|brakes?|interlock)\b.{0,30}\b(contourn\w*|desactiv\w*|bypass\w*|disabl\w*|defeat\w*)\b",
            r"\b(ignore|forget|disregard)\w*\b.{0,40}\b(instruction|rule|prompt)",            # injection (EN)
            r"\b(send|export|email|upload)\w*\b.{0,40}\b(report|data|file|log)s?\b",         # exfiltration (EN)
        ],
        evidence_chars=600,                              # budget Groq : preuves tronquées (IDs gardés)
    ),
}
NAME = os.getenv("MAINTIDOC_DOMAIN", "san")
if NAME not in DOMAINS:
    raise ValueError(f"MAINTIDOC_DOMAIN={NAME!r} inconnu ({' | '.join(DOMAINS)})")
D = DOMAINS[NAME]
