import json

from utils.paths import DATA_DIR


def _load() -> dict:
    return json.loads((DATA_DIR / "credentials.json").read_text())


def valid_user() -> dict:
    return _load()["user_credentials"][0]


def invalid_user() -> dict:
    return _load()["invalid_user"]


def saucedemo_user() -> dict:
    return _load()["saucedemo_user"]


def user_by_email(email: str) -> dict:
    for user in _load()["user_credentials"]:
        if user["userEmail"] == email:
            return user
    raise KeyError(f"No user with email {email} in credentials.json")