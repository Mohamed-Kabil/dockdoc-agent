# LLMographie — MaintiDoc SAN

Méthode : *LLMography: Transforming Human–AI Conversations into Traceability, Oversight, and Auditability Indicators*
(M. Bousmah, arXiv:2606.29437, 2026). Principe : ne pas seulement déclarer *qu'*une IA a été utilisée, mais documenter
*comment*, à partir des traces de conversation. « Les labels ne sont pas des jugements moraux » (§4.2).

## 1. Périmètre et sources de la trace

| Élément | Valeur |
|---|---|
| Outil | Claude Code (CLI, Windows), agent avec outils (shell, lecture/écriture de fichiers, recherche web) |
| Modèle | `claude-sonnet-5-5` (seul modèle relevé dans les journaux) |
| Période couverte | 21 → 28 novembre 2026, 5 sessions |
| Trace analysée | Journaux JSONL locaux de Claude Code (`~/.claude/projects/…MaintiDoc-SAN/*.jsonl`) : chaque message, appel d'outil et modification de fichier |
| Preuves annexes du dépôt | `REPORT_2026-11-28.md`, `data/logs/*.log` et `*.jsonl` (évaluations), `data/logs/predictions_*.md` (prédictions écrites **avant** les runs), `backup_*/`, `app_backup_*.py`, tests |
| Modèle *dans* le produit | `qwen2.5vl:7b` via Ollama (local) : c'est un composant de MaintiDoc, pas un outil de production du code ; hors périmètre de cette LLMographie |

**Hors trace (non visible, donc non évalué)** : le code et le notebook antérieurs au 21/11 (`app.py` v0,
`MaintiDoc_SAN_Qwen3_8_JSON_c.ipynb`), les schémas PNG (datés d'octobre), et l'origine des cahiers des charges collés
dans les sessions (rédigés à la main ou avec un autre outil : la trace ne permet pas de le dire). L'usage éventuel
d'autres assistants en dehors de Claude Code n'est pas couvert.

## 2. Vue d'ensemble des interactions

| Mesure | Valeur |
|---|---|
| Sessions | 5 |
| Messages humains (hors notifications système) | 57, dont 14 cahiers des charges collés (≈ 43 000 caractères au total) et 43 messages courts de pilotage |
| Interruptions humaines (« stop it NOW », clics « Esc ») | 3 interruptions explicites + 1 arrêt d'évaluation ordonné |
| Appels d'outils de l'IA | ≈ 400 (shell, édition, lecture, recherche) |
| Commandes de test (`pytest`) lancées par l'IA | 22 ; suite finale : **31 tests passent** |
| Commandes Git en écriture | **0** (interdites à chaque session par l'utilisateur ; le dossier n'est pas un dépôt Git) |

## 3. Tableau par session (format du tableau 6 de l'article)

| ID | Date | Type de tâche | Msgs humains | Label | Qualité prompt | Direction humaine | Auditabilité | Traçabilité |
|---|---|---|---|---|---|---|---|---|
| S1 `3d378d35` | 21/11 | Choix du modèle selon le matériel (RAM, CPU), installation Ollama | 7 | B | 65 | 75 | 60 | 40 |
| S2 `12d80eb3` | 25→27/11 | Feuille de route étapes 1→4 : Qdrant, LangGraph, évaluation ; bascule Groq → Qwen local | 38 | C | 82 | 88 | 80 | 72 |
| S3 `02fc20f4` | 27→28/11 | Correctifs phase 1, serveur MCP, approbation humaine (interrupt/resume), phase 3 préparée | 5 | C | 92 | 85 | 85 | 78 |
| S4 `bb780cf3` | 28/11 | Run d'évaluation v2 autonome (prédictions → run → rapport) | 2 | C | 88 | 80 | 85 | 80 |
| S5 `300e057d` | 28/11 | Refonte de l'interface Streamlit, test UI, cette LLMographie | 5 | C | 90 | 85 | 85 | 85 |

Fichiers modifiés par l'IA (appels Edit/Write relevés) : `maintidoc.py` (40), `agent.py` (22), `test_maintidoc.py` (6),
`eval.py` (4), `app.py` (4), `maintenance.py`, `mcp_server.py`, `test_mcp.py`, `test_shortcut.py`, `test_ui.py`,
scripts de run, fichiers de prédictions et `REPORT_2026-11-28.md`.

## 4. Indicateurs globaux (format du tableau 5 de l'article)

Échelle de l'article (§4.3) : 0–20 très faible, 21–40 faible, 41–60 moyen, 61–80 bon, 81–100 fort.

| Indicateur | Valeur | Justification tirée de la trace |
|---|---|---|
| Type de conversation | Développement logiciel agentique (code, tests, évaluation, documentation) | — |
| **Label recommandé** | **C — Co-produit humain–IA** | Conception, contraintes et décisions humaines ; quasi tout le code écrit par l'IA (voir §5) |
| Qualité des prompts | **85** | Cahiers des charges avec objectifs, limites dures (« NEVER git… », « Don't touch .env »), critères d'acceptation et ordre d'exécution ; S1 plus exploratoire |
| Direction humaine | **86** | Décisions humaines tracées : local uniquement (« keep it local »), abandon de Groq, `THRESHOLD = 0.05`, ordre garde → règle d'alarme → recherche → gate → VLM, refus de l'option C, arrêt d'une évaluation |
| Initiative humaine | **85** | Feuille de route, architecture et choix techniques fixés par l'utilisateur ; réserve : la rédaction des cahiers collés n'est pas visible |
| Supervision humaine | **78** | Audit en lecture seule demandé (27/11), vérifications « avec preuves », prédictions écrites avant chaque run, tests exigés ; mais plusieurs sessions en mode autonome (« nobody answers questions »), contrôlées a posteriori par rapport |
| Dépendance à l'IA | **Élevée** (implémentation) / **Modérée** (conception) | Pas de modification de code humaine visible dans la trace ; l'IA a exécuté, testé et rédigé les rapports |
| Auditabilité | **78** | Journaux complets, logs d'évaluation horodatés, sauvegardes avant modification, prédictions pré-enregistrées ; faiblesse : pas d'historique Git |
| Traçabilité du résultat final | **72** | Chaque fichier se relie à des appels d'édition dans les journaux ; mais sans Git, l'état final ne se rattache pas ligne à ligne à une session, et le code antérieur au 21/11 est hors trace |
| Risque de confidentialité | **Faible à modéré** | Du 25 au 27/11, des extraits du manuel (fictif) ont été envoyés à l'API cloud Groq ; clé API dans `.env` (aujourd'hui vide), jamais affichée ; une recherche web sur un auteur public (cette session) ; depuis le 27/11, inférence 100 % locale |

## 5. Contribution humain / IA

**Humain** : objectif et feuille de route (RAG multimodal → Qdrant → LangGraph → MCP), contraintes d'architecture
(local seul, aucune écriture sans approbation humaine, jeton créé uniquement par le clic « Approuver »), méthode
d'évaluation (prédire avant de lancer, sous-ensembles, baseline), arbitrages (seuil du reranker, ordre du pipeline,
options acceptées ou refusées), gestion des ressources (arrêt des runs, redémarrage du PC), direction visuelle de l'UI.

**IA** : écriture et modification du code (`maintidoc.py`, `agent.py`, `maintenance.py`, `mcp_server.py`, `app.py`),
tests unitaires, lancement et suivi des évaluations, diagnostic des échecs, rapports de travail, conseils (choix du
modèle selon la machine, Ollama vs Groq), recherche de cette méthode et rédaction de ce document.

## 6. Points forts, faiblesses, risques

- **Forts** : limites dures répétées à chaque session et respectées (0 écriture Git) ; protocole de type
  pré-enregistrement (fichiers `predictions_*.md` avant les runs) ; sauvegardes horodatées avant chaque refonte ;
  décisions de conception prises par l'humain et visibles dans le texte.
- **Faiblesses** : pas de Git, donc la traçabilité dépend des journaux locaux (supprimables) ; sessions autonomes
  longues où la supervision n'arrive qu'à la fin ; origine des cahiers collés non documentée.
- **Risques** : dépendance élevée à l'IA pour l'implémentation, d'où l'intérêt pour l'étudiant de pouvoir expliquer
  chaque module (soutenance) ; usage passé d'une API cloud (Groq) pour un projet désormais déclaré « local ».

**Pistes pour améliorer les scores** : `git init` avec un commit par session (traçabilité ↑) ; noter l'origine des
cahiers des charges ; conserver les journaux JSONL avec le rendu (auditabilité ↑).

## 7. Limites de cette analyse

- **Auto-évaluation** : ce document a été produit par l'IA évaluée (Claude), à partir de ses propres journaux. Comme
  l'auto-application de l'article (§7), les scores sont des **estimations argumentées, pas des preuves** de
  paternité ou d'exactitude, et doivent être relus par l'étudiant.
- **Barème** : l'article ne publie ni formules ni grille de notation (ses scores viennent d'un analyseur LLM). Les
  scores ci-dessus suivent la grille de lecture de l'échelle 0–100 de l'article, appliquée aux preuves citées dans
  chaque justification.
- Les comptages viennent d'une lecture automatique des journaux JSONL (messages humains hors notifications système,
  appels Edit/Write, commandes contenant `pytest`) ; ils sont approximatifs pour la session en cours.
- Ce qui se passe hors de Claude Code (autres assistants, modifications manuelles, discussions orales) n'est pas visible.

## 8. Déclaration d'usage de l'IA

Le développement de MaintiDoc SAN a été réalisé avec l'assistant de programmation Claude Code (modèle
`claude-sonnet-5-5`, Anthropic), du 21 au 28 novembre 2026. L'IA a écrit la majeure partie du code, des tests et des
rapports de travail, sous la direction de l'étudiant, qui a défini la feuille de route, l'architecture, les contraintes
de sécurité, la méthode d'évaluation, et a validé ou refusé chaque étape. Les résultats ont été vérifiés par des
tests automatisés et des évaluations enregistrées. L'IA n'est pas citée comme auteur : elle ne peut pas assumer la
responsabilité du contenu ni rendre compte du travail. Label LLMographie recommandé : **C — Co-produit humain–IA**.

> *À compléter par l'étudiant* : outils d'IA utilisés hors de Claude Code (s'il y en a), et origine des cahiers des
> charges collés.
