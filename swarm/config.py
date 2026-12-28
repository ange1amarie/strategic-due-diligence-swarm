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
