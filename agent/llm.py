"""Single entry point for every LLM call: rate limit, retries, and usage accounting.

Both the classic RAG and the agentic RAG go through invoke(), so calls, tokens and time
are measured the same way for both.
"""
import os
import re
import threading
import time
from collections import deque
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import asdict, dataclass
from functools import lru_cache

from agent.config import (LLM_MODEL, LLM_PROVIDER, LLM_RETRIES, MAX_OUTPUT_TOKENS, REQUESTS_PER_MINUTE)


class LLMError(RuntimeError):
    """The LLM could not answer (after retries)."""


class DailyQuotaError(LLMError):
    """The free daily quota is used up: retrying today is useless."""


@dataclass
class Usage:
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    llm_s: float = 0.0
    wait_s: float = 0.0      # time spent waiting for the free-tier rate limit, reported separately

    def as_dict(self) -> dict:
        return asdict(self)


_usage: ContextVar[Usage | None] = ContextVar("usage", default=None)


@contextmanager
def track_usage():
    """Collect the usage of all LLM calls made inside the block."""
    usage = Usage()
    token = _usage.set(usage)
    try:
        yield usage
    finally:
        _usage.reset(token)


class RateLimiter:
    """Sliding window: at most n requests in any 60 seconds (bursts are allowed)."""

    def __init__(self, per_minute: int):
        self.n, self.times, self.lock = per_minute, deque(), threading.Lock()

    def wait(self) -> float:
        waited = 0.0
        while True:
            with self.lock:
                now = time.monotonic()
                while self.times and now - self.times[0] > 60:
                    self.times.popleft()
                if len(self.times) < self.n:
                    self.times.append(now)
                    return waited
                pause = 60 - (now - self.times[0]) + 0.05
            time.sleep(pause)
            waited += pause


_limiter = RateLimiter(REQUESTS_PER_MINUTE)


@lru_cache(maxsize=1)
def get_llm():
    key_name = {"gemini": "GEMINI_API_KEY", "groq": "GROQ_API_KEY"}[LLM_PROVIDER]
    key = os.getenv(key_name)
    if not key:
        raise LLMError(f"{key_name} is missing. Copy .env.example to .env and add your key.")
    if LLM_PROVIDER == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        # No temperature: this model uses fixed sampling and ignores the parameter.
        return ChatGoogleGenerativeAI(model=LLM_MODEL, api_key=key, max_output_tokens=MAX_OUTPUT_TOKENS,
                                      max_retries=1, timeout=60)
    from langchain_groq import ChatGroq
    return ChatGroq(model=LLM_MODEL, api_key=key, temperature=0, max_tokens=MAX_OUTPUT_TOKENS, max_retries=0)


def _redact(text: str) -> str:
    return re.sub(r"(AIza|AQ\.|gsk_)[\w\-]+", "[key]", text)


def invoke(runnable, messages):
    """Call the LLM with the rate limit and retries, and record its usage.
    A runnable built with with_structured_output(include_raw=True) returns {"raw", "parsed"}."""
    usage = _usage.get() or Usage()
    for attempt in range(1, LLM_RETRIES + 1):
        usage.wait_s += _limiter.wait()
        start = time.perf_counter()
        try:
            result = runnable.invoke(messages)
        except Exception as exc:
            usage.llm_s += time.perf_counter() - start
            text = str(exc)
            if re.search(r"per.?day|PerDay|\(RPD\)|\(TPD\)", text):
                raise DailyQuotaError(f"Daily free quota of {LLM_MODEL} is used up.") from exc
            transient = re.search(r"429|500|502|503|504|RESOURCE_EXHAUSTED|UNAVAILABLE|overloaded|timed? ?out|connection", text, re.I)
            if not transient or attempt == LLM_RETRIES:
                raise LLMError(_redact(text)[:300]) from exc
            hint = re.search(r"retry(?:Delay|\s+in)\D{0,6}([\d.]+)", text)
            pause = min(float(hint.group(1)) + 1 if hint else 5 * attempt, 60)
            time.sleep(pause)
            usage.wait_s += pause
            continue
        usage.llm_s += time.perf_counter() - start
        message = result["raw"] if isinstance(result, dict) else result
        meta = message.usage_metadata or {}
        usage.calls += 1
        usage.input_tokens += meta.get("input_tokens", 0)
        usage.output_tokens += meta.get("output_tokens", 0)
        return result


def text_of(message) -> str:
    """Plain text of a LangChain message, whatever the provider's content format."""
    content = message.content
    if isinstance(content, str):
        return content.strip()
    return "".join(b if isinstance(b, str) else b.get("text", "") for b in content).strip()


def structured(schema, messages):
    """Ask for an answer that follows a Pydantic schema."""
    method = {"method": "json_schema"} if LLM_PROVIDER == "groq" else {}
    result = invoke(get_llm().with_structured_output(schema, include_raw=True, **method), messages)
    if result["parsed"] is None:
        raise LLMError(f"The model did not return a valid {schema.__name__}.")
    return result["parsed"]
