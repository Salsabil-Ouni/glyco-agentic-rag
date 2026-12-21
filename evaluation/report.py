"""Tables and charts of the comparison, from runs.jsonl and scores.jsonl.   Run:  python evaluation/report.py"""
import json
import re
import sys
from pathlib import Path
from statistics import mean, median

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.stdout.reconfigure(encoding="utf-8")
from evaluation.questions import QUESTIONS  # noqa: E402

OUT = HERE / "figures"
NEW = {"D9", "D10", "D11", "D12", "S4", "S5", "W3", "C5"}      # written before the corrections of the agent
REFUSAL = re.compile(r"cannot find this information|ne trouve pas cette information", re.I)
NAMES = {"classic": "RAG classique", "agentic_docs": "Agentic (documents)", "agentic_full": "Agent unique", "multi_agent": "Multi-agent"}
COLORS = {"classic": "#8A94A6", "agentic_docs": "#4C9BE8", "agentic_full": "#2457A6", "multi_agent": "#E08A2E"}
GROUPS = {"documents": "Documents", "sql": "SQL", "web": "Web", "combined": "Combinées"}


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def load_rows(folder: Path = HERE) -> list[dict]:
    """Runs joined with the judge's scores. Two corrections of the "unsupported" lists, the same for all systems:
    a refusal sentence is not a factual claim, and the verdicts checked by hand are listed in audit.json."""
    scores = {(s["system"], s["id"]): s for s in read(folder / "scores.jsonl")}
    for s in scores.values():
        s["unsupported"] = [u for u in s["unsupported"] if not REFUSAL.search(u)]
    for a in json.loads((folder / "audit.json").read_text(encoding="utf-8")):
        if (a["system"], a["id"]) in scores:
            scores[a["system"], a["id"]][a["field"]] = a["value"]
    items = {q["id"]: q for q in QUESTIONS}
    return [{**r, **scores[r["system"], r["id"]], "group": items[r["id"]]["group"], "complex": items[r["id"]]["complex"]}
            for r in read(folder / "runs.jsonl") if (r["system"], r["id"]) in scores]


def summary(rows: list[dict]) -> dict:
    return {"n": len(rows),
            "correct": 100 * mean(r["correctness"] for r in rows) / 2,
            "fully": sum(r["correctness"] == 2 for r in rows),
            "relevance": 100 * mean(r["relevance"] for r in rows) / 2,
            "halluc": sum(bool(r["unsupported"]) for r in rows),
            "time": mean(r["compute_s"] for r in rows), "time_med": median(r["compute_s"] for r in rows),
            "tokens_in": sum(r["usage"]["input_tokens"] for r in rows), "tokens_out": sum(r["usage"]["output_tokens"] for r in rows),
            "calls": sum(r["usage"]["calls"] for r in rows)}


def table(rows: list[dict], systems: list[str]) -> list[str]:
    lines = ["| Système | Exactitude | Réponses complètes | Pertinence | Réponses avec affirmation non étayée | Temps moyen (médian) | "
             "Tokens entrée + sortie | Appels LLM |", "|---|---|---|---|---|---|---|---|"]
    for s in systems:
        m = summary([r for r in rows if r["system"] == s])
        lines.append(f"| {NAMES[s]} | {m['correct']:.0f} % | {m['fully']}/{m['n']} | {m['relevance']:.0f} % | {m['halluc']}/{m['n']} | "
                     f"{m['time']:.1f} s ({m['time_med']:.1f} s) | {m['tokens_in']} + {m['tokens_out']} | {m['calls']} |")
    return lines


def style(ax, title: str, ylabel: str) -> None:
    ax.set_title(title, fontsize=11, loc="left", fontweight="bold")
    ax.set_ylabel(ylabel)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)


def bars(ax, values: dict, fmt: str) -> None:
    b = ax.bar([NAMES[s].replace(" ", "\n", 1) for s in values], list(values.values()), color=[COLORS[s] for s in values], width=0.6)
    ax.bar_label(b, fmt=fmt, padding=2, fontsize=9)
    ax.margins(y=0.15)


def before_after(rows: list[dict]) -> list[str]:
    """Agentic systems before and after the two corrections, on the 17 first questions (which revealed the problems)
    and on the 8 new ones (written before the corrections)."""
    if not (HERE / "before" / "scores.jsonl").exists():
        return []
    old = load_rows(HERE / "before")
    lines = ["## 5. Avant et après les corrections de l'agent", "", "| Système | Questions | Exactitude avant | Exactitude après | "
             "Appels LLM avant | Appels LLM après |", "|---" * 6 + "|"]
    for s in ("agentic_docs", "agentic_full", "multi_agent"):
        for name, new in (("17 premières", False), ("8 nouvelles", True)):
            b, a = ([r for r in part if r["system"] == s and (r["id"] in NEW) == new] for part in (old, rows))
            ids = {r["id"] for r in b} & {r["id"] for r in a}
            if ids:
                mb, ma = (summary([r for r in part if r["id"] in ids]) for part in (b, a))
                lines.append(f"| {NAMES[s]} | {name} ({len(ids)}) | {mb['correct']:.0f} % | {ma['correct']:.0f} % | {mb['calls']} | {ma['calls']} |")
    return [*lines, ""]


def main() -> None:
    OUT.mkdir(exist_ok=True)
    rows = load_rows()
    all_systems = ["classic", "agentic_full", "multi_agent"]
    ids = set.intersection(*({r["id"] for r in rows if r["system"] == s} for s in all_systems))   # answered by every system
    rows = [r for r in rows if r["id"] in ids]
    docs = [r for r in rows if r["group"] == "documents"]
    md = ["# Résultats de la comparaison", "", f"{len(ids)} questions sur {len(QUESTIONS)} (celles traitées et notées pour tous les systèmes).", "", "## 1. Sources identiques : documents uniquement", "",
          *table(docs, ["classic", "agentic_docs"]), "", "## 2. Toutes les questions, toutes les sources", "", *table(rows, all_systems), "",
          "## 3. Exactitude par type de question", "", "| Type | " + " | ".join(NAMES[s] for s in all_systems) + " |", "|---" * 4 + "|"]
    by_group = {}
    subsets = {**{n: [r for r in rows if r["group"] == g] for g, n in GROUPS.items()},
               "Questions simples": [r for r in rows if not r["complex"]], "Questions complexes": [r for r in rows if r["complex"]]}
    for name, sub in subsets.items():
        if not sub:
            continue
        by_group[name] = {s: summary([r for r in sub if r["system"] == s])["correct"] for s in all_systems}
        md.append(f"| {name} | " + " | ".join(f"{by_group[name][s]:.0f} %" for s in all_systems) + " |")
    md += ["", "## 4. Détail par question (exactitude /2)", "", "| Question | " + " | ".join(NAMES.values()) + " |", "|---" * 5 + "|"]
    cell = {(r["system"], r["id"]): r for r in rows}
    for q in QUESTIONS:
        vals = [f"{cell[s, q['id']]['correctness']}" + (" ⚠" if cell[s, q["id"]]["unsupported"] else "") if (s, q["id"]) in cell else "-" for s in NAMES]
        md.append(f"| {q['id']} {q['q'][:80]} | " + " | ".join(vals) + " |")
    md += ["", "⚠ : le juge a relevé au moins une affirmation non étayée.", ""]
    md += before_after(rows)
    (HERE / "results.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))

    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6))
    two = ["classic", "agentic_docs"]
    for ax, key, title, label, fmt in ((axes[0], "correct", "Exactitude", "%", "%.0f"), (axes[1], "time", "Temps moyen", "secondes", "%.1f"),
                                       (axes[2], None, "Tokens par question", "tokens", "%.0f")):
        m = {s: summary([r for r in docs if r["system"] == s]) for s in two}
        bars(ax, {s: m[s][key] if key else (m[s]["tokens_in"] + m[s]["tokens_out"]) / m[s]["n"] for s in two}, fmt)
        style(ax, title, label)
    fig.tight_layout(); fig.savefig(OUT / "documents_seuls.png", dpi=170); plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 4))
    names = list(by_group)
    for k, s in enumerate(all_systems):
        b = ax.bar([i + (k - 1) * 0.27 for i in range(len(names))], [by_group[n][s] for n in names], width=0.25, color=COLORS[s], label=NAMES[s])
        ax.bar_label(b, fmt="%.0f", padding=2, fontsize=8)
    ax.set_xticks(range(len(names)), names)
    ax.set_ylim(0, 112)
    style(ax, "Exactitude par type de question", "%")
    ax.legend(frameon=False, ncols=3, loc="upper center", bbox_to_anchor=(0.5, -0.1))
    fig.tight_layout(); fig.savefig(OUT / "exactitude_par_type.png", dpi=170); plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6))
    m = {s: summary([r for r in rows if r["system"] == s]) for s in all_systems}
    bars(axes[0], {s: m[s]["time"] for s in all_systems}, "%.1f"); style(axes[0], "Temps moyen par question", "secondes")
    bars(axes[1], {s: (m[s]["tokens_in"] + m[s]["tokens_out"]) / m[s]["n"] for s in all_systems}, "%.0f"); style(axes[1], "Tokens par question", "tokens")
    bars(axes[2], {s: m[s]["calls"] / m[s]["n"] for s in all_systems}, "%.1f"); style(axes[2], "Appels LLM par question", "appels")
    fig.tight_layout(); fig.savefig(OUT / "cout.png", dpi=170); plt.close(fig)


if __name__ == "__main__":
    main()
