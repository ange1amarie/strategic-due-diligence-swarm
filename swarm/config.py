"""Settings, kept in one place."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / ".cache"
SNAPSHOT_DIR = ROOT / "data" / "snapshots"
RUNS_DIR = ROOT / "runs"

# The SEC allows at most 10 requests per second. Stay well below it.
MIN_SECONDS_BETWEEN_REQUESTS = 0.25
CACHE_MAX_AGE_SECONDS = 24 * 60 * 60

# Companies whose SEC data is saved in the repository, for offline runs.
SNAPSHOT_TICKERS = {"WDFC": 105132}


def sec_user_agent():
    """The SEC asks automated callers to say who they are."""
    value = os.environ.get("SEC_USER_AGENT", "").strip()
    if "@" not in value:
        raise RuntimeError(
            "Set SEC_USER_AGENT to your name and email address, for example:\n"
            '  export SEC_USER_AGENT="Jane Doe jane@example.com"\n'
            "Or add --offline to use the saved WD-40 data."
        )
    return value


# --- AI model -------------------------------------------------------------

MODEL = "claude-sonnet-5-6"
# US dollars per million tokens. Update these if MODEL changes.
INPUT_PRICE = 2.00
OUTPUT_PRICE = 10.00
MAX_OUTPUT_TOKENS = 14_000           # includes the model's thinking
MODEL_TIMEOUT_SECONDS = 240

# A run stops calling the model before it could pass this amount.
MAX_COST_PER_RUN = 1.00

# How much filing text each analyst reads, in characters.
MAX_PASSAGE_CHARACTERS = 90_000
SECOND_LOOK_CHARACTERS = 36_000      # new passages read when a question is left open
SECOND_LOOK_OUTPUT_TOKENS = 7_000
MAX_EXTRA_QUESTIONS = 3              # added by the lead to the standard questions

# Web search, for market context only.
WEB_SEARCH_TOOL = "web_search_20250305"
MAX_WEB_SEARCHES = 3
WEB_BLOCKED_DOMAINS = ["sec.gov"]    # the team already reads the filing itself
WEB_SEARCH_PRICE = 0.01              # US dollars per search
WEB_INPUT_TOKENS = 60_000            # allowance for search results when reserving cost
