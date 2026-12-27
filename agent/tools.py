"""The tools of the agent: documents, SQL, web, and the glycan mass calculator.

Every tool returns an Observation. `status` is "ok", "empty" (nothing useful: the agent is told to
reformulate) or "error" (the message is given to the agent so that it can correct itself).
A tool never raises: a failing source must not stop the agent.
"""
import re
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from langchain_core.tools import tool

from agent.config import (DB_PATH, QUESTION_PASSAGES, SQL_MAX_ROWS, SQL_TIMEOUT_S, WEB_BACKENDS, WEB_EXCERPT_CHARS,
                          WEB_MAX_RESULTS, WEB_PAGES_READ, WEB_RETRY_PAUSE_S, WEB_TIMEOUT_S)
from agent.guardrails import check_sql
from agent.mass import glycan_mass, mz, parse_composition


@dataclass
class Observation:
    status: str
    text: str
    sources: list[dict] = field(default_factory=list)   # {"label", "kind", "detail", "url"}


def _next_label(kind: str, registry: dict) -> str:
    """'SQL 1', 'SQL 2', 'Web 1'...: numbered over the whole turn, so a label is never ambiguous."""
    return f"{kind} {1 + sum(label.startswith(kind + ' ') for label in registry)}"


# ------------------------------------------------------------------ 1. documents
_NAME = re.compile(r"(?<![\w-])(?=[\w-]{4,})[\w-]*[A-Z][\w-]*[A-Z][\w-]*(?![\w-])")   # CarbArrayART, jPOST, MIRAGE, UniCarb-DR


def with_exact_name(query: str, chunks: list[dict]) -> list[dict]:
    """Chunks containing, word for word, a proper name of the query. The distance is unreliable for very short
    queries: "CarbArrayART" alone is at 0.63 from the article about it."""
    names = [re.compile(rf"(?<![\w-]){re.escape(n)}(?![\w-])", re.I) for n in _NAME.findall(query)]
    return [c for c in chunks if any(n.search(c["text"]) for n in names)]


def run_documents(query: str, registry: dict, question: str = "") -> Observation:
    """Retriever of the previous project: hybrid search, re-ranking, neighbouring chunks, threshold.
    The best QUESTION_PASSAGES passages for the user's question are added: when the agent shortens it into
    keywords, the passage that answers it can drop out of the Top-k."""
    from src.config import DISTANCE_THRESHOLD
    from src.prompt import doc_name
    from src.retrieval import expand_with_neighbors, retrieve

    chunks = retrieve(query)
    if question and question.strip().lower() != query.strip().lower():
        seen = {(c["source"], c["chunk_index"]) for c in chunks}
        chunks += [c for c in retrieve(question, k=QUESTION_PASSAGES) if (c["source"], c["chunk_index"]) not in seen]
    best = min((c["distance"] for c in chunks), default=1.0)
    if best > DISTANCE_THRESHOLD:
        chunks = with_exact_name(query, chunks)
    if not chunks:
        return Observation("empty", f"No relevant passage (best distance {best:.2f} > {DISTANCE_THRESHOLD}). "
                                    "Rephrase it as a complete question with other terms, or use another source.")
    context = expand_with_neighbors(chunks)
    sources, parts = {}, []
    for c in context:
        label = f"{doc_name(c['source'])}, p. {c['page']}"
        sources[label] = {"label": label, "kind": "document", "detail": f"{c['source']}, page {c['page']}", "url": None}
        parts.append(f"[{label}]\n{c['text']}")
    return Observation("ok", "\n\n".join(parts), list(sources.values()))


# ------------------------------------------------------------------ 2. SQL (read only)
def db_schema() -> str:
    """CREATE TABLE statements with their comments, given to the LLM so that it can write the query."""
    text = (DB_PATH.parent / "schema.sql").read_text(encoding="utf-8")
    return "\n\n".join(re.findall(r"CREATE TABLE.*?\);", text, re.S))


def execute_sql(sql: str) -> tuple[list[str], list[tuple]]:
    """Validate and run one SELECT. Barriers: parser check, read-only connection, time limit, row limit."""
    safe = check_sql(sql)
    con = sqlite3.connect(f"{DB_PATH.as_uri()}?mode=ro", uri=True)
    try:
        deadline = time.monotonic() + SQL_TIMEOUT_S
        con.set_progress_handler(lambda: time.monotonic() > deadline, 10_000)
        cur = con.execute(safe)
        return [d[0] for d in cur.description], cur.fetchall()
    finally:
        con.close()


def run_sql(sql: str, registry: dict) -> Observation:
    try:
        columns, rows = execute_sql(sql)
    except (ValueError, sqlite3.Error) as exc:
        return Observation("error", f"SQL error: {exc}. Correct the query and try again.")
    if not rows or all(v is None for r in rows for v in r):
        return Observation("empty", "The query returned no data. Check the filter values "
                                    "(spelling, gene symbol instead of protein name, LIKE) and try again.")
    label = _next_label("SQL", registry)
    shown = rows[:SQL_MAX_ROWS]
    lines = [" | ".join(columns)] + [" | ".join("NULL" if v is None else str(v) for v in r) for r in shown]
    if len(rows) > SQL_MAX_ROWS:
        lines.append(f"(only the first {SQL_MAX_ROWS} rows are shown: use COUNT or a filter for totals)")
    return Observation("ok", f"[{label}] {len(shown)} row(s)\n" + "\n".join(lines),
                       [{"label": label, "kind": "sql", "detail": " ".join(sql.split()), "url": None}])


# ------------------------------------------------------------------ 3. web
def _page_excerpt(url: str, query: str) -> str:
    """Open a result page and keep the passages closest to the query (snippets alone are often too short).
    Returns "" if the site refuses automated access or needs JavaScript: the snippet is then used alone."""
    from ddgs import DDGS
    from src.lexical import coverage, tokenize
    try:
        page = DDGS(timeout=WEB_TIMEOUT_S).extract(url)["content"]
    except Exception:
        return ""
    page = re.sub(r"\]\[\d+\]|[\[\]]|[\u2500-\u257f]+", " ", page)          # link markers and table borders
    page = re.sub(r"\s+", " ", page)
    size, step = 400, 300
    windows = [page[i:i + size] for i in range(0, max(len(page) - 100, 1), step)]
    words = set(tokenize(query))
    ranked = sorted(range(len(windows)), key=lambda i: -coverage(words, set(tokenize(windows[i]))))
    best = sorted(ranked[:WEB_EXCERPT_CHARS // size])
    return " [...] ".join(windows[i].strip() for i in best) if len(page) > 200 else ""


def _web_hits(query: str) -> list[dict]:
    from ddgs import DDGS
    try:
        hits = DDGS(timeout=WEB_TIMEOUT_S).text(query, max_results=WEB_MAX_RESULTS, backend=WEB_BACKENDS)
    except Exception as exc:
        if "No results" not in str(exc):
            raise
        hits = []
    return [h for h in hits if h.get("href", "").startswith("http")]


def run_web(query: str, registry: dict) -> Observation:
    query = re.sub(r"\bsite:\S+|\bOR\b|[\"“”]", " ", query).strip()       # operators give poor results here
    try:
        hits = _web_hits(query)
        if not hits:   # the free engines often return nothing for a query that works a few seconds later
            time.sleep(WEB_RETRY_PAUSE_S)
            hits = _web_hits(query)
    except Exception as exc:
        return Observation("error", f"Web search failed: {str(exc)[:150]}. Try once more or use another source.")
    if not hits:
        return Observation("empty", "The web search returned nothing. Use fewer and simpler keywords.")
    with ThreadPoolExecutor(WEB_PAGES_READ) as pool:
        pages = list(pool.map(lambda h: _page_excerpt(h["href"], query), hits[:WEB_PAGES_READ]))
    pages += [""] * (len(hits) - len(pages))
    seen, sources, parts = dict(registry), [], []
    for h, page in zip(hits, pages):
        label = next((k for k, s in seen.items() if s["url"] == h["href"]), None) or _next_label("Web", seen)
        seen[label] = {"label": label, "kind": "web", "detail": h["title"], "url": h["href"]}
        sources.append(seen[label])
        parts.append(f"[{label}] {h['title']}\n{h['href']}\n{h['body']}" + (f"\nFrom the page: {page}" if page else ""))
    return Observation("ok", "\n\n".join(parts), sources)


# ------------------------------------------------------------------ 4. mass calculator
def run_mass(registry: dict, composition: str = "", adduct: str = "Na", charge: int = 1,
             permethylated: bool = False) -> Observation:
    try:
        comp = parse_composition(composition)
        mass = glycan_mass(comp, permethylated)
        value = mz(mass, adduct, charge)
    except ValueError as exc:
        return Observation("error", str(exc))
    label = _next_label("Calc", registry)
    form = "permethylated" if permethylated else "underivatised"
    ion = f"[M{adduct}]" if adduct.startswith("-") else f"[M+{charge if charge > 1 else ''}{adduct}]"
    text = (f"[{label}] {composition}, {form}, free reducing end: monoisotopic mass {mass:.4f} Da; "
            f"m/z {value:.4f} for {ion}, charge {charge}.")
    return Observation("ok", text, [{"label": label, "kind": "calculation", "detail": text.split("] ", 1)[1], "url": None}])


# ------------------------------------------------------------------ declarations shown to the LLM
# The LLM only sees names, docstrings and arguments; agent/graph.py runs the functions above.
@tool
def search_documents(query: str) -> str:
    """Search the corpus of 4 scientific articles: the MIRAGE MS reporting guidelines (2025 update),
    GlycoPOST (2021), GlycoPOST with UniCarb-DR (2025), and CarbArrayART (glycan microarray software, 2022).
    It is the reference source for these subjects: definitions, guidelines, repositories, file formats,
    software features and workflows. Use it before the web for them.
    query: one complete question in English about one subject ("Which system does X use to upload files?"). Full
    questions find the right passage much more often than keywords."""


@tool
def query_database(sql: str) -> str:
    """Run one read-only SQLite SELECT. Use it for counts, lists, masses, compositions, comparisons and
    rankings about human glycoproteins, their glycans and their glycosylation sites (data from GlyGen)."""


@tool
def search_web(query: str) -> str:
    """Search the web. Use it for recent or external facts missing from the articles and the database:
    news, current versions and statistics, events, people, other tools.
    query: a few plain keywords, without quotation marks or operators."""


@tool
def compute_glycan_mass(composition: str, adduct: str = "Na", charge: int = 1, permethylated: bool = False) -> str:
    """Compute exactly the monoisotopic mass and the m/z of a glycan. Never compute a mass yourself.
    composition: for example Hex5HexNAc4Fuc1NeuAc2. adduct: H, Na, K, NH4 or -H (negative mode)."""


def get_tools(enabled: tuple[str, ...]) -> list:
    """Declarations of the enabled tools; the database schema is added to the SQL tool."""
    tools = {"documents": search_documents, "sql": query_database, "web": search_web, "mass": compute_glycan_mass}
    sql_doc = query_database.description.split("\n\nSchema:")[0]
    query_database.description = f"{sql_doc}\n\nSchema:\n{db_schema()}"
    return [tools[name] for name in enabled]


RUNNERS = {
    "search_documents": lambda args, reg, q: run_documents(args["query"], reg, q),
    "query_database": lambda args, reg, q: run_sql(args["sql"], reg),
    "search_web": lambda args, reg, q: run_web(args["query"], reg),
    "compute_glycan_mass": lambda args, reg, q: run_mass(reg, **args),
}


def run_tool(name: str, args: dict, registry: dict, question: str = "") -> Observation:
    """Run a tool by name; any unexpected failure becomes an "error" observation.
    question: the user's question of the turn (used by the document search)."""
    if name not in RUNNERS:
        return Observation("error", f"Unknown tool '{name}'.")
    try:
        return RUNNERS[name](args, registry, question)
    except Exception as exc:
        return Observation("error", f"{name} failed: {type(exc).__name__}: {str(exc)[:200]}")
