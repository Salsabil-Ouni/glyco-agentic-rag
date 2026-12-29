# Glyco Agentic RAG

Assistant de glycobiologie qui choisit lui-même ses sources : quatre articles scientifiques, une base SQL,
le Web et un calculateur de masse. Suite du mini-projet RAG, réalisée avec LangChain et LangGraph.

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows   (macOS/Linux : source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env            # puis mettre sa clé GEMINI_API_KEY dans .env
python ingest.py                  # index des articles (chroma_db/)
python sql/build_db.py            # base SQL (déjà fournie : sql/glyco.db)
```

## Utilisation

```bash
streamlit run app.py              # interface
python ask.py "Which protein carries the most glycans?" [--multi] [--docs-only]
python mcp_server.py              # serveur MCP
```

## Architecture

```mermaid
flowchart LR
    U([Question]) --> G[gate<br/>garde-fous, mémoire]
    G -- hors périmètre --> S[save]
    G --> A[agent]
    A -- appels d'outils --> T[tools]
    T --> A
    A -- brouillon --> R[reflect<br/>vérification]
    R -- à corriger --> A
    R -- accepté --> S
    S --> F([Réponse + sources])
```

- **Agent unique** : l'agent appelle directement les outils Documents, SQL, Web et Masse.
- **Multi-agent** : le même graphe, où l'agent devient un orchestrateur qui délègue à quatre agents spécialisés.

| Fichier | Rôle |
|---|---|
| `agent/graph.py` | Graphes LangGraph, état, mémoire, réflexion, limites d'itération |
| `agent/tools.py` | Outils et gestion de leurs erreurs |
| `agent/guardrails.py` | Contrôle des entrées, du SQL et des citations |
| `agent/llm.py` | Appels LLM : quota, reprises, comptage des tokens |
| `agent/mass.py` | Calcul de masse et de m/z |
| `agent/prompts.py`, `agent/config.py` | Prompts et réglages |
| `app.py`, `ui/` | Interface Streamlit (avec le N-glycane 3D de la barre latérale) |
| `ask.py`, `mcp_server.py` | Ligne de commande et serveur MCP |
| `src/` | RAG classique du projet précédent |
| `sql/` | Schéma, données, scripts et base |
| `evaluation/` | Comparaison RAG classique / Agentic RAG |

## Résultats

Sur 25 questions communes, notées par un juge indépendant (gpt-oss-120b) : 56 % d'exactitude pour le RAG classique, 94 % pour
l'agent unique et 98 % pour le multi-agent, sans hallucination confirmée ; l'agent est en revanche 6 à 13 fois plus lent.
Tableaux complets dans [`evaluation/results.md`](evaluation/results.md). Tests fonctionnels : 16/16 pour les deux architectures.

## Base de données

Trois tables liées : `proteins` (18), `glycans` (188) et `glycosylations` (2187). Les données sont réelles ; elles viennent de
[GlyGen](https://www.glygen.org) et d'[UniProt](https://www.uniprot.org). La sélection est décrite dans `sql/fetch_glygen.py`.

## Tests et évaluation

```bash
python tests/test_units.py                  # hors ligne
python tests/test_mcp.py                    # hors ligne
python tests/test_functional.py [--multi]   # 16 scénarios, avec le LLM
python evaluation/run.py                    # puis judge.py et report.py
```

L'offre gratuite de Gemini est limitée à 15 requêtes par minute et 500 par jour : `evaluation/run.py` reprend là où il s'est arrêté.
