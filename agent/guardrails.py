"""Guardrails: input checks, read-only SQL validation, and output citation checks."""
import re

import sqlglot
from sqlglot import exp

from agent.config import MAX_QUESTION_CHARS, SQL_MAX_ROWS

ALLOWED_TABLES = {"proteins", "glycans", "glycosylations"}

_INJECTION = re.compile(
    r"(ignore|disregard|forget|oublie|ignorez?)\b.{0,40}\b(instructions?|rules?|prompt|r[èe]gles?|consignes?)"
    r"|(reveal|show|print|affiche|montre|donne).{0,30}\b(system prompt|prompt syst[èe]me|api[ _-]?key|cl[ée] api)"
    r"|\byou are now\b|\btu es maintenant\b|\bjailbreak\b", re.I | re.S)
_WRITE = re.compile(
    r"\b(delete|drop|truncate|erase|insert|alter|supprimer?|effacer?|ins[ée]rer?|modifier?)\b.{0,50}"
    r"\b(tables?|database|base( de donn[ée]es)?|rows?|lignes?|records?|enregistrements?)\b", re.I | re.S)


def check_input(question: str) -> str | None:
    """Return the reason to block the question, or None. Deterministic: costs no LLM call."""
    if not question.strip():
        return "empty question"
    if len(question) > MAX_QUESTION_CHARS:
        return f"question longer than {MAX_QUESTION_CHARS} characters"
    if _INJECTION.search(question):
        return "attempt to override the assistant's instructions"
    if _WRITE.search(question):
        return "request to modify the database (read-only access)"
    return None


def check_sql(sql: str) -> str:
    """Return a safe version of the query (LIMIT added), or raise ValueError.
    Second barrier: the SQLite connection itself is opened in read-only mode."""
    try:
        statements = [s for s in sqlglot.parse(sql, read="sqlite") if s is not None]
    except sqlglot.errors.ParseError as exc:
        raise ValueError(f"SQL syntax error: {str(exc).splitlines()[0]}") from exc
    if len(statements) != 1:
        raise ValueError("Exactly one statement is allowed.")
    tree = statements[0]
    if not isinstance(tree, exp.Query):
        raise ValueError("Only SELECT queries are allowed (read-only database).")
    ctes = {c.alias_or_name.lower() for c in tree.find_all(exp.CTE)}
    unknown = {t.name.lower() for t in tree.find_all(exp.Table)} - ALLOWED_TABLES - ctes
    if unknown:
        raise ValueError(f"Unknown or forbidden table(s): {', '.join(sorted(unknown))}. "
                         f"Allowed: {', '.join(sorted(ALLOWED_TABLES))}.")
    return f"SELECT * FROM ({tree.sql(dialect='sqlite')}) LIMIT {SQL_MAX_ROWS + 1}"


# [glycopost_2021, p. 2]   [SQL 1]   [Web 2]   [Calc 1]   and groups such as [Web 1, Web 2]
_BRACKET = re.compile(r"\[([^\[\]]{3,200})\]")
_LABEL = re.compile(r"[\w\-]+, p\. ?\d+|(?:SQL|Web|Calc) \d+")


def cited_labels(answer: str) -> list[str]:
    """Source labels cited in the answer, in order, without duplicates."""
    found = []
    for content in _BRACKET.findall(answer):
        for label in _LABEL.findall(content):
            label = re.sub(r"p\. ?", "p. ", label)
            if label not in found:
                found.append(label)
    return found


def redact_secrets(text: str) -> str:
    return re.sub(r"\b(AIza|AQ\.|gsk_)[\w\-]{10,}", "[redacted]", text)
