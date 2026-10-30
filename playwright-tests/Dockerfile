# Runs the Playwright test suite in a container, so it behaves the same on every machine.
FROM python:3.12-slim

WORKDIR /app

# xvfb = a virtual screen, because a few tests launch a headed browser themselves.
# xauth is only needed if xvfb-run is used; kept so either way works.
RUN apt-get update \
    && apt-get install -y --no-install-recommends xvfb xauth \
    && rm -rf /var/lib/apt/lists/*

# Dependencies first: Docker reuses this layer until requirements.txt changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && python -m playwright install --with-deps chromium firefox

# Then the tests themselves (see .dockerignore for what is left out)
COPY . .

ENV DISPLAY=:99 \
    PYTHONUNBUFFERED=1
ENTRYPOINT ["sh", "-c", "Xvfb :99 -screen 0 1280x1024x24 -nolisten tcp & sleep 2; exec pytest -o addopts= --junitxml=reports/results.xml --html=reports/report.html --self-contained-html \"$@\"", "sh"]

# Default: the smoke tests. Anything after the image name replaces this.
CMD ["-m", "smoke"]