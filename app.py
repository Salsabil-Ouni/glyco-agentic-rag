"""Streamlit interface of the agentic RAG.   Run:  streamlit run app.py"""
import uuid

import streamlit as st

from agent.config import LLM_MODEL, MAX_REFLECTIONS, MAX_STEPS
from agent.graph import ALL_SOURCES, ask
from agent.llm import DailyQuotaError

SOURCE_NAMES = {"documents": "Documents (4 articles)", "sql": "Base SQL (GlyGen)", "web": "Web", "mass": "Calcul de masse"}
ICONS = {"ok": "✅", "empty": "🔍", "error": "⚠️", "revise": "🔁", "blocked": "⛔", "limit": "⏱️"}

st.set_page_config(page_title="Glyco Agentic RAG", page_icon="🧬", layout="wide")


@st.cache_resource(show_spinner="Chargement des modèles...")
def warm_up() -> bool:
    from src.retrieval import retrieve
    retrieve("warm up")
    return True


warm_up()
state = st.session_state
state.setdefault("thread", uuid.uuid4().hex)
state.setdefault("turns", [])


def new_conversation() -> None:
    state.thread, state.turns = uuid.uuid4().hex, []


with st.sidebar:
    st.header("Options")
    architecture = st.radio("Architecture", ["single", "multi"], on_change=new_conversation,
                            format_func={"single": "Agent unique", "multi": "Multi-agent (orchestrateur)"}.get)
    enabled = tuple(k for k in ALL_SOURCES if st.checkbox(SOURCE_NAMES[k], value=True, key=f"src_{k}", on_change=new_conversation))
    st.caption(f"LLM : {LLM_MODEL}  \nLimites : {MAX_STEPS} étapes, {MAX_REFLECTIONS} corrections")
    st.button("Nouvelle conversation", on_click=new_conversation)

st.title("🧬 Glyco Agentic RAG")
st.caption("Questions en français ou en anglais. L'agent choisit lui-même ses sources : articles, base de données, Web, calcul de masse.")


def render(turn: dict) -> None:
    r = turn["result"]
    with st.chat_message("user"):
        st.write(turn["question"])
    with st.chat_message("assistant"):
        st.markdown(r["answer"])
        if r["status"] == "answered" and not r["verified"]:
            st.warning("Réponse non validée par l'étape de vérification : à contrôler dans les sources.")
        if r["sources"]:
            st.markdown("**Sources**")
            for s in r["sources"]:
                if s["kind"] == "sql":
                    st.markdown(f"- **[{s['label']}]**")
                    st.code(s["detail"], language="sql", wrap_lines=True)
                else:
                    link = f"[{s['detail']}]({s['url']})" if s["url"] else s["detail"]
                    st.markdown(f"- **[{s['label']}]** {link}")
        u = r["usage"]
        st.caption(f"{u['calls']} appel{'s' if u['calls'] > 1 else ''} LLM · {u['input_tokens']} + {u['output_tokens']} tokens · {r['compute_s']:.1f} s"
                   + (f" (+ {u['wait_s']:.0f} s d'attente du quota gratuit)" if u["wait_s"] > 1 else ""))
        with st.expander(f"Trace : {len(r['trace'])} étape{'s' if len(r['trace']) > 1 else ''}"):
            for i, e in enumerate(r["trace"], start=1):
                st.markdown(f"**{i}. {ICONS.get(e['status'], '')} {e['node']}** : {e['action']}"
                            + (f" ({e['seconds']} s)" if "seconds" in e else ""))
                if e["detail"]:
                    st.code(e["detail"], language=None, wrap_lines=True)
                if e["result"]:
                    st.text(e["result"][:700] + (" [...]" if len(e["result"]) > 700 else ""))


for past in state.turns:
    render(past)

if question := st.chat_input("Posez votre question / Ask your question"):
    if not enabled:
        st.error("Activez au moins une source.")
        st.stop()
    with st.spinner("L'agent cherche..."):
        try:
            result = ask(question, state.thread, architecture, enabled)
        except DailyQuotaError:
            st.error("Le quota gratuit du jour est épuisé. Réessayez demain.")
            st.stop()
    state.turns.append({"question": question, "result": result})
    st.rerun()
