"""The agentic RAG as LangGraph graphs.

Both architectures share the same graph; only the tools and the prompt of the main agent change:

    START -> gate -> agent <-> tools
               |       |  ^
               v       v  | (correction)
              END <- reflect

- single: the agent calls the tools itself (documents, SQL, web, mass calculator);
- multi:  the agent is an orchestrator whose "tools" are specialised agents, each one being a
          small LangGraph graph (agent <-> tools) with a single tool.
"""
import re
import time
import uuid
from datetime import date
from functools import lru_cache
from typing import Literal, TypedDict

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import StructuredTool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from agent import prompts
from agent.config import HISTORY_TURNS, MAX_REFLECTIONS, MAX_STEPS, SPECIALIST_MAX_STEPS
from agent.guardrails import check_input, cited_labels, redact_secrets, says_not_found
from agent.llm import DailyQuotaError, LLMError, get_llm, invoke, structured, text_of, track_usage
from agent.tools import Observation, get_tools, run_tool

ALL_SOURCES = ("documents", "sql", "web", "mass")


class State(TypedDict, total=False):
    # conversation memory: kept between the turns of a thread by the checkpointer
    history: list[dict]            # [{"question", "answer"}]
    # current turn: reset by the gate node
    question: str
    standalone: str                # question rewritten with the help of the history
    messages: list                 # messages of the main agent
    steps: int                     # tool turns used
    reflections: int               # corrections requested
    registry: dict                 # label -> source, every source seen during the turn
    evidence: list[str]            # raw tool results, read by the reviewer
    trace: list[dict]              # every action and observation, shown in the interface
    answer: str
    status: str                    # "answered", "blocked", "out_of_scope"
    verified: bool                 # accepted by the reviewer


def _event(node: str, action: str, detail: str = "", result: str = "", status: str = "ok", **extra) -> dict:
    return {"node": node, "action": action, "detail": detail, "result": result, "status": status, **extra}


def _today() -> str:
    return date.today().isoformat()


# ================================================================== gate: guardrails + memory
class Gate(BaseModel):
    """Scope check and contextualised question."""
    standalone_question: str = Field(description="the last question, understandable without the conversation")
    in_scope: bool = Field(description="true if related to the scope or to the conversation itself")


def _history_text(history: list[dict]) -> str:
    return "\n".join(f"User: {h['question']}\nAssistant: {h['answer'][:1200]}" for h in history[-HISTORY_TURNS:])


def gate_node(state: State) -> dict:
    question, history = state["question"], state.get("history", [])
    fresh = {"messages": [], "steps": 0, "reflections": 0, "registry": {}, "evidence": [], "answer": "",
             "verified": False, "standalone": question, "status": "answered", "trace": [], "history": history}
    reason = check_input(question)
    if reason:
        return {**fresh, "status": "blocked", "answer": prompts.REFUSAL_BLOCKED,
                "trace": [_event("gate", "input guardrail", question, reason, "blocked")]}
    gate = structured(Gate, [SystemMessage(prompts.GATE), HumanMessage(
        f"CONVERSATION:\n{_history_text(history) or '(none)'}\n\nLAST QUESTION:\n{question}")])
    standalone = gate.standalone_question.strip() or question
    event = _event("gate", "scope check", question, f"in scope: {gate.in_scope}; question used: {standalone}",
                   "ok" if gate.in_scope else "blocked")
    if not gate.in_scope:
        return {**fresh, "status": "out_of_scope", "answer": prompts.REFUSAL_SCOPE, "trace": [event]}
    context = f"Previous conversation:\n{_history_text(history)}\n\n" if history else ""
    return {**fresh, "standalone": standalone, "trace": [event],
            "messages": [HumanMessage(f"{context}Question: {standalone}")],
            # what was already said is valid evidence for questions about the conversation
            "evidence": [f"(previous conversation)\n{_history_text(history)}"] if history else []}


# ================================================================== agent and tools nodes (reused by every agent)
def make_agent_node(name: str, system: str, tools: list, max_steps: int):
    def node(state: State) -> dict:
        messages = [SystemMessage(system.replace("{today}", _today())), *state["messages"]]
        llm = get_llm()
        if state["steps"] < max_steps:
            llm = llm.bind_tools(tools)
        else:  # iteration limit: no more tools, answer with what was found
            messages.append(HumanMessage("Search limit reached. Write the final answer now from the results above, "
                                         "and say what could not be found."))
        reply = invoke(llm, messages)
        text = text_of(reply)
        if reply.tool_calls:
            wanted = ", ".join(c["name"] for c in reply.tool_calls)
            event = _event(name, "decision", text, f"calls {wanted}")
        else:
            event = _event(name, "draft answer" if max_steps == MAX_STEPS else "report", "", text,
                           "ok" if state["steps"] < max_steps else "limit")
        return {"messages": [*state["messages"], reply], "answer": text, "trace": [*state["trace"], event]}
    return node


def make_tools_node(execute, name: str = "tools"):
    """execute(tool_name, args, registry, question) -> (Observation, raw evidence texts, nested trace)"""
    def node(state: State) -> dict:
        registry, evidence, trace = dict(state["registry"]), list(state["evidence"]), list(state["trace"])
        messages = list(state["messages"])
        # a call that failed may be retried unchanged; one that worked (or found nothing) is not repeated
        done = {(e["action"], e["detail"]) for e in trace if e["node"] == name and e["status"] != "error"}
        for call in messages[-1].tool_calls:
            detail = "; ".join(f"{k}={v}" for k, v in call["args"].items())
            start = time.perf_counter()
            nested: list[dict] = []
            if (call["name"], detail) in done:
                obs = Observation("empty", "This exact call was already made: use its result above, reformulate, or use another tool.")
            else:
                obs, texts, nested = execute(call["name"], call["args"], registry, state.get("standalone", ""))
                evidence += texts
            if obs.status != "error":
                done.add((call["name"], detail))
            registry.update({s["label"]: s for s in obs.sources})
            trace += nested
            trace.append(_event(name, call["name"], detail, obs.text, obs.status,
                                seconds=round(time.perf_counter() - start, 2)))
            messages.append(ToolMessage(f"<observation status=\"{obs.status}\">\n{obs.text}\n</observation>",
                                        tool_call_id=call["id"], name=call["name"]))
        return {"messages": messages, "steps": state["steps"] + 1, "registry": registry,
                "evidence": evidence, "trace": trace}
    return node


def _execute_tool(name: str, args: dict, registry: dict, question: str = ""):
    obs = run_tool(name, args, registry, question)
    # the reviewer needs the query as well as the result (a number alone cannot be checked)
    query = "; ".join(f"{k}={v}" for k, v in args.items())
    return obs, [f"{name}({query}):\n{obs.text}"] if obs.status == "ok" else [], []


def _wants_tools(state: State) -> bool:
    last = state["messages"][-1]
    return isinstance(last, AIMessage) and bool(last.tool_calls)


# ================================================================== specialised agents (architecture 2)
SPECIALISTS = {
    "documents": ("document agent", "Search the scientific articles of the corpus with complete questions in English, not keywords; "
                                    "for a broad task, search each aspect separately."),
    "sql": ("SQL agent", "Write SQLite SELECT queries (joins, filters, aggregations) for the schema given with the tool. "
                         "Report the figures exactly."),
    "web": ("web agent", "Search the web for recent or external facts. Prefer official sites and publications, and "
                         "give the date of a figure when it is known."),
    "mass": ("mass spectrometry agent", "Compute glycan masses and m/z values with the calculator. Never compute yourself. "
                                        "If the task gives no composition, say that it is missing."),
}
DELEGATION = {
    "documents": "Document agent: 4 articles on the MIRAGE MS guidelines, GlycoPOST, UniCarb-DR and CarbArrayART "
                 "(definitions, guidelines, repositories, formats, software features).",
    "sql": "SQL agent: relational database of human glycoproteins, their glycans (composition, mass, type) and "
           "glycosylation sites from GlyGen (counts, lists, comparisons, rankings).",
    "web": "Web agent: recent or external facts missing from the articles and the database (news, current versions "
           "and statistics, events, people, other tools).",
    "mass": "Mass spectrometry agent: exact monoisotopic mass and m/z of a glycan from its composition, for a given "
            "adduct, charge and derivatisation. The task must contain the composition (e.g. Hex5HexNAc4NeuAc2).",
}


@lru_cache(maxsize=None)
def build_specialist(kind: str):
    """A small graph: agent <-> its single tool, limited to SPECIALIST_MAX_STEPS."""
    role, advice = SPECIALISTS[kind]
    system = prompts.SPECIALIST.replace("{role}", role).replace("{advice}", advice)
    g = StateGraph(State)
    g.add_node("agent", make_agent_node(role, system, get_tools((kind,)), SPECIALIST_MAX_STEPS))
    g.add_node("tools", make_tools_node(_execute_tool, f"{role} tool"))
    g.add_edge(START, "agent")
    g.add_conditional_edges("agent", _wants_tools, {True: "tools", False: END})
    g.add_edge("tools", "agent")
    return g.compile()


def _delegate(name: str, args: dict, registry: dict, question: str = ""):
    """Run the specialised agent behind ask_<kind>_agent(task). It also receives the user's question
    (for the document search, see run_documents)."""
    kind = name.removeprefix("ask_").removesuffix("_agent")
    if kind not in SPECIALISTS:
        return Observation("error", f"Unknown agent '{name}'."), [], []
    try:
        out = build_specialist(kind).invoke({"messages": [HumanMessage(f"Task: {args['task']}")], "steps": 0,
                                             "registry": dict(registry), "evidence": [], "trace": [],
                                             "standalone": question})
    except DailyQuotaError:
        raise
    except Exception as exc:  # one failing agent must not stop the others
        return Observation("error", f"The {SPECIALISTS[kind][0]} failed: {str(exc)[:200]}"), [], []
    new = [s for label, s in out["registry"].items() if label not in registry]
    return Observation("ok" if out["evidence"] else "empty", out["answer"], new), out["evidence"], out["trace"]


def _delegation_tools(enabled: tuple[str, ...]) -> list:
    class Task(BaseModel):
        task: str = Field(description="precise and self-contained task")
    return [StructuredTool(name=f"ask_{k}_agent", description=DELEGATION[k], args_schema=Task, func=lambda task: task)
            for k in enabled]


# ================================================================== reflection
class Part(BaseModel):
    """One part of the question."""
    part: str = Field(description="a few words")
    requested: Literal["articles", "database", "web", "none"]
    used: Literal["articles", "database", "web", "none"]


SOURCE_NAMES = {   # words by which a question names a source (English, French)
    "articles": re.compile(r"\b(articles?|papers?|documents?|corpus|publications?)\b", re.I),
    "database": re.compile(r"\b(database|base de donn[ée]es)\b", re.I),
    "web": re.compile(r"\b(web|internet|online|en ligne)\b", re.I),
}


def wrong_sources(parts: list[Part], question: str = "") -> list[str]:
    """Parts answered from another source than the one they name. The LLM reads, the code compares.
    A source that the question itself also names is never wrong: the LLM sometimes gives the source named at the
    start ("According to the articles, ... ? And how many ... in our database?") to every part."""
    named = {s for s, words in SOURCE_NAMES.items() if words.search(question)}
    return [f"The part '{p.part}' must be answered from the {p.requested} only, not from the {p.used}. If this source does "
            "not give the information, say so." for p in parts
            if "none" not in (p.requested, p.used) and p.requested != p.used and p.used not in named]


class Review(BaseModel):
    """Verdict on the draft answer."""
    grounded: bool
    parts: list[Part]
    complete: bool
    feedback: str = Field(description="what to correct or search, empty if nothing")


def reflect_node(state: State) -> dict:
    """Check the draft: first the citations (deterministic), then grounding and completeness (LLM)."""
    answer, problems = redact_secrets(state["answer"]), []
    cited = cited_labels(answer)
    unknown = [label for label in cited if label not in state["registry"]]
    if not answer:
        problems.append("The answer is empty.")
    if unknown:
        problems.append(f"These citations do not exist: {', '.join(unknown)}. Use only the labels shown in the results.")
    if answer and state["registry"] and not cited and not state.get("history") and not says_not_found(answer):
        problems.append("No source is cited. Add the label after each statement, or say the information was not found.")
    if not problems:
        evidence = "\n\n---\n\n".join(state["evidence"])[:24_000] or "(no tool result)"
        try:
            review = structured(Review, [SystemMessage(prompts.REVIEWER), HumanMessage(
                f"QUESTION:\n{state['standalone']}\n\nEVIDENCE:\n{evidence}\n\nDRAFT:\n{answer}")])
            problems += wrong_sources(review.parts, state["standalone"])
            if not (review.grounded and review.complete):
                problems.append(review.feedback or "The draft is not fully supported by the evidence.")
        except DailyQuotaError:
            raise
        except LLMError as exc:  # the review is a safety net: its failure must not lose the answer
            return {"answer": answer, "verified": False,
                    "trace": [*state["trace"], _event("reflect", "review", "", f"review unavailable: {exc}", "error")]}

    if not problems:
        return {"answer": answer, "verified": True,
                "trace": [*state["trace"], _event("reflect", "review", "", "accepted")]}
    feedback = " ".join(problems)
    trace = [*state["trace"], _event("reflect", "review", "", feedback, "revise")]
    if state["reflections"] >= MAX_REFLECTIONS:   # limit reached: remove invented labels, flag the answer
        for label in unknown:
            answer = re.sub(rf"\s*\[{re.escape(label)}\]", "", answer)
        return {"answer": answer or prompts.NOT_FOUND, "verified": False, "reflections": state["reflections"] + 1,
                "trace": trace}
    return {"reflections": state["reflections"] + 1, "trace": trace, "messages": [*state["messages"], HumanMessage(
        f"REVIEW of your draft: {feedback}\nSearch again if needed, then write the corrected full answer "
        "(only the answer, without mentioning this review).")]}


def _after_reflect(state: State) -> str:
    rejected = state["trace"][-1]["status"] == "revise" and state["reflections"] <= MAX_REFLECTIONS
    return "agent" if rejected else "save"


def save_node(state: State) -> dict:
    """Add the turn to the conversation memory."""
    return {"history": [*state.get("history", []), {"question": state["question"], "answer": state["answer"]}]}


# ================================================================== graph
@lru_cache(maxsize=None)
def build_graph(architecture: str = "single", enabled: tuple[str, ...] = ALL_SOURCES):
    """Compile the graph. architecture: "single" or "multi". enabled: sources the agent may use."""
    if architecture == "single":
        agent = make_agent_node("agent", prompts.AGENT, get_tools(enabled), MAX_STEPS)
        tools = make_tools_node(_execute_tool)
    elif architecture == "multi":
        agent = make_agent_node("orchestrator", prompts.ORCHESTRATOR, _delegation_tools(enabled), MAX_STEPS)
        tools = make_tools_node(_delegate, "delegation")
    else:
        raise ValueError(f"Unknown architecture: {architecture}")
    g = StateGraph(State)
    g.add_node("gate", gate_node)
    g.add_node("agent", agent)
    g.add_node("tools", tools)
    g.add_node("reflect", reflect_node)
    g.add_node("save", save_node)
    g.add_edge(START, "gate")
    g.add_conditional_edges("gate", lambda s: s["status"] == "answered", {True: "agent", False: "save"})
    g.add_conditional_edges("agent", _wants_tools, {True: "tools", False: "reflect"})
    g.add_edge("tools", "agent")
    g.add_conditional_edges("reflect", _after_reflect, ["agent", "save"])
    g.add_edge("save", END)
    return g.compile(checkpointer=InMemorySaver())


def ask(question: str, thread_id: str | None = None, architecture: str = "single",
        enabled: tuple[str, ...] = ALL_SOURCES) -> dict:
    """Ask a question. Use the same thread_id to continue a conversation.

    Returns answer, sources (cited ones), trace, usage, seconds, status, verified, steps, reflections.
    Never raises, except DailyQuotaError.
    """
    config = {"configurable": {"thread_id": thread_id or uuid.uuid4().hex}, "recursion_limit": 40}
    start = time.perf_counter()
    with track_usage() as usage:
        try:
            s = build_graph(architecture, tuple(enabled)).invoke({"question": question}, config)
        except DailyQuotaError:
            raise
        except Exception as exc:
            s = {"answer": "Le service est momentanément indisponible, réessayez. "
                           "/ The service is temporarily unavailable, please try again.",
                 "status": "error", "registry": {}, "steps": 0, "reflections": 0, "verified": False,
                 "trace": [_event("system", "error", "", f"{type(exc).__name__}: {str(exc)[:300]}", "error")]}
    seconds = time.perf_counter() - start
    registry = s["registry"]
    return {"answer": s["answer"], "status": s["status"], "verified": s["verified"],
            "sources": [registry[label] for label in cited_labels(s["answer"]) if label in registry],
            "trace": s["trace"], "steps": s["steps"], "reflections": s["reflections"],
            "evidence": s.get("evidence", []), "standalone": s.get("standalone", question),
            "usage": usage.as_dict(), "seconds": seconds, "compute_s": seconds - usage.wait_s}
