"""Settings of the agentic layer (the classic RAG keeps its own settings in src/config.py)."""
import os

from dotenv import load_dotenv

from src.config import ROOT_DIR

load_dotenv(ROOT_DIR / ".env")

# ---------------------------------------------------------------- LLM (shared by classic and agentic RAG)
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "gemini")          # "gemini" or "groq"
MODELS = {"gemini": "gemini-3.5-flash-lite", "groq": "openai/gpt-oss-120b"}
LLM_MODEL = os.getenv("LLM_MODEL", MODELS[LLM_PROVIDER])
MAX_OUTPUT_TOKENS = 2048
REQUESTS_PER_MINUTE = 14                                    # free tier: 15 requests per minute
LLM_RETRIES = 3

# ---------------------------------------------------------------- SQL
DB_PATH = ROOT_DIR / "sql" / "glyco.db"
SQL_MAX_ROWS = 50
SQL_TIMEOUT_S = 5

# ---------------------------------------------------------------- web
WEB_BACKENDS = "yahoo,yandex"                               # engines that return real URLs, no API key
WEB_MAX_RESULTS = 5
WEB_TIMEOUT_S = 15
WEB_PAGES_READ = 3                                          # best results whose page is opened
WEB_EXCERPT_CHARS = 1200                                    # text kept per page
WEB_RETRY_PAUSE_S = 2                                       # one new try when a search returns nothing

# ---------------------------------------------------------------- documents
QUESTION_PASSAGES = 4        # best passages for the user's own question (same Top-k as the agent's query), added to them

# ---------------------------------------------------------------- limits
MAX_STEPS = 6                # agent turns with tools, per question
SPECIALIST_MAX_STEPS = 3     # same, for one specialised agent (multi-agent architecture)
MAX_REFLECTIONS = 2          # corrections requested by the reviewer
HISTORY_TURNS = 4            # previous turns given to the LLM (conversation memory)
MAX_QUESTION_CHARS = 1000
