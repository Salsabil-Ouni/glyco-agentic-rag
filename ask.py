"""Ask one question in the terminal and print the full trace.

Run:  python ask.py "your question" [--multi] [--docs-only]
"""
import sys
import textwrap

from agent.graph import ALL_SOURCES, ask


def show(result: dict) -> None:
    for e in result["trace"]:
        text = textwrap.shorten(" ".join(e["result"].split()), 260)
        print(f"  [{e['node']}] {e['action']} ({e['status']}) {textwrap.shorten(e['detail'], 300)}\n      -> {text}")
    print(f"\n{result['answer']}\n")
    for s in result["sources"]:
        print(f"  [{s['label']}] {s['detail']} {s['url'] or ''}")
    u = result["usage"]
    print(f"\n  status {result['status']}, verified {result['verified']} | {u['calls']} LLM calls, {u['input_tokens']} + "
          f"{u['output_tokens']} tokens | {result['compute_s']:.1f} s (+ {u['wait_s']:.1f} s rate limit)")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    words = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not words:
        sys.exit(__doc__)
    show(ask(" ".join(words), architecture="multi" if "--multi" in sys.argv else "single",
             enabled=("documents",) if "--docs-only" in sys.argv else ALL_SOURCES))
