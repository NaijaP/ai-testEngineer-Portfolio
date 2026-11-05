"""
Shared pytest setup for the evals.

- This folder is put on sys.path (pytest does it for a root conftest.py), so evals can
  import `config` and `apps.*` without sys.path tricks in every file.
- Each test gets a marker from its folder: evals/agent -> agent, evals/rag -> rag, ...
  so you can run one group with `pytest -m rag`.
- If an API key is missing, the evals are skipped instead of failing on the first call.
- `pause_between_goldens`: evals that run one golden per test wait between goldens, so the
  free-tier judge stays under Groq's per-minute limits (EVAL_PAUSE_SECONDS, default 60).
"""

import os
import time
from pathlib import Path

import pytest
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

REQUIRED_KEYS = ["GROQ_API_KEY"]   # agent and judge both run on Groq (open-weight models)
GROUPS = {"agent", "rag", "chatbot", "safety"}


def pytest_collection_modifyitems(config, items):
    missing = [key for key in REQUIRED_KEYS if not os.getenv(key)]
    for item in items:
        group = Path(str(item.fspath)).parent.name
        if group in GROUPS:
            item.add_marker(getattr(pytest.mark, group))
        if missing:
            item.add_marker(pytest.mark.skip(reason=f"missing {', '.join(missing)} (see env.example)"))


PAUSE_SECONDS = int(os.getenv("EVAL_PAUSE_SECONDS", "60"))   # 0 on a paid tier
_pause_state = {"first": True}


@pytest.fixture
def pause_between_goldens():
    """Wait before every golden except the first, so the judge's token budget can refill."""
    if not _pause_state["first"] and PAUSE_SECONDS > 0:
        print(f"\n[pause] waiting {PAUSE_SECONDS}s before the next golden (EVAL_PAUSE_SECONDS)")
        time.sleep(PAUSE_SECONDS)
    _pause_state["first"] = False
    yield
