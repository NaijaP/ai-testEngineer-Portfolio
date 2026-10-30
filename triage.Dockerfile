# Runs the whole flow: regression -> triage agent -> retry -> self-healing -> final decision.
FROM python:3.12-slim

WORKDIR /app

# xvfb = a virtual screen for the tests that open a headed browser
RUN apt-get update \
    && apt-get install -y --no-install-recommends xvfb xauth \
    && rm -rf /var/lib/apt/lists/*

# Playwright environment at /app/.venv (the script looks for it exactly there)
COPY playwright-tests/requirements.txt playwright-tests/requirements.txt
RUN python -m venv .venv \
    && .venv/bin/pip install --no-cache-dir -r playwright-tests/requirements.txt \
    && .venv/bin/python -m playwright install --with-deps chromium firefox

# Agents environment at /app/ai-agents/.venv, plus the embedding model downloaded at build time
COPY ai-agents/requirements.txt ai-agents/requirements.txt
RUN python -m venv ai-agents/.venv \
    && ai-agents/.venv/bin/pip install --no-cache-dir -r ai-agents/requirements.txt \
    && ai-agents/.venv/bin/python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

# The code itself (see .dockerignore: secrets and local files are NOT copied)
COPY . .

ENV DISPLAY=:99 \
    PYTHONUNBUFFERED=1
ENTRYPOINT ["sh", "-c", "Xvfb :99 -screen 0 1280x1024x24 -nolisten tcp & sleep 2; exec python scripts/run_regression_triage.py -o addopts= \"$@\"", "sh"]

# Default: the tests that fail on purpose, so the agents have something to do
CMD ["-m", "triage_demo"]