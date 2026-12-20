"""Run every system on the common question set. Resumable: finished answers are kept in runs.jsonl.

Run:  python evaluation/run.py
Same LLM, same retriever, same machine for all systems. Times exclude the waiting imposed by the free-tier
rate limit (recorded separately), and the local models are loaded before the first measure.
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.stdout.reconfigure(encoding="utf-8")

from agent.config import LLM_MODEL  # noqa: E402
from agent.graph import ask  # noqa: E402
from agent.llm import DailyQuotaError, track_usage  # noqa: E402
from evaluation.questions import load  # noqa: E402

RUNS = HERE / "runs.jsonl"


def classic(question: str) -> dict:
    """The previous project: one retrieval, one LLM call."""
    from src.generation import answer_question
    from src.prompt import format_context
    start = time.perf_counter()
    with track_usage() as usage:
        r = answer_question(question)
    seconds = time.perf_counter() - start
    return {"answer": r["answer"], "evidence": [format_context(r["context"])] if r["context"] else [], "steps": 1,
            "reflections": 0, "verified": None, "status": "refused" if r["refused"] else "answered",
            "usage": usage.as_dict(), "compute_s": seconds - usage.wait_s}


SYSTEMS = {
    "classic": classic,
    "agentic_docs": lambda q: ask(q, enabled=("documents",)),           # same source as the classic RAG
    "agentic_full": lambda q: ask(q, architecture="single"),
    "multi_agent": lambda q: ask(q, architecture="multi"),
}


def main() -> None:
    done = set()
    if RUNS.exists():
        done = {(r["system"], r["id"]) for r in map(json.loads, RUNS.read_text(encoding="utf-8").splitlines())}
    from src.retrieval import retrieve
    retrieve("warm up")
    for item in load():
        for system, run in SYSTEMS.items():
            if (system, item["id"]) in done or (system == "agentic_docs" and item["group"] != "documents"):
                continue
            try:
                r = run(item["q"])
            except DailyQuotaError as exc:
                sys.exit(f"{exc} Run the script again tomorrow: it will continue from here.")
            if r["status"] == "error":     # technical failure: not saved, so that it is run again
                print(f"{item['id']} {system}: ERROR {r['trace'][-1]['result'][:200]}", flush=True)
                continue
            keep = {k: r[k] for k in ("answer", "evidence", "steps", "reflections", "verified", "status", "usage", "compute_s")}
            tools = [e["action"] for e in r.get("trace", []) if "seconds" in e]
            with open(RUNS, "a", encoding="utf-8") as f:
                f.write(json.dumps({"system": system, "id": item["id"], "model": LLM_MODEL, "tools": tools, **keep},
                                   ensure_ascii=False) + "\n")
            u = r["usage"]
            print(f"{item['id']} {system:<13} {u['calls']:>2} calls {u['input_tokens'] + u['output_tokens']:>6} tokens "
                  f"{r['compute_s']:>5.1f} s  {' '.join(r['answer'].split())[:110]}", flush=True)


if __name__ == "__main__":
    main()
