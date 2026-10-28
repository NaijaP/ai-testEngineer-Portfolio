import json

from utils.paths import DATA_DIR

def _load() -> dict:
    return json.loads((DATA_DIR / "credentials.json").read_text())


def valid_user() -> dict:
    return _load()["user_credentials"][0]


def invalid_user() -> dict:
    return _load()["invalid_user"]