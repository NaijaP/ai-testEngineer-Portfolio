import pytest
from playwright.sync_api import Playwright, APIRequestContext

USERNAME = "emilys"
PASSWORD = "emilyspass"


@pytest.fixture(scope="module")
def api(playwright: Playwright) -> APIRequestContext:
    context = playwright.request.new_context(base_url="https://dummyjson.com")
    yield context
    context.dispose()


@pytest.fixture(scope="module")
def token(api) -> str:
    response = api.post("/auth/login", data={"username": USERNAME, "password": PASSWORD})
    assert response.ok, f"Login failed: {response.status} {response.text()}"
    return response.json()["accessToken"]


@pytest.mark.api
@pytest.mark.smoke
def test_me_returns_logged_in_user(api, token):
    response = api.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status == 200
    assert response.json()["username"] == USERNAME


@pytest.mark.api
def test_me_without_token_is_rejected(playwright: Playwright):
    anonymous = playwright.request.new_context(base_url="https://dummyjson.com")
    response = anonymous.get("/auth/me")
    assert response.status == 401
    anonymous.dispose()