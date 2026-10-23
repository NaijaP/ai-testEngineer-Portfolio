"""Network interception: mock, modify, block, observe.

Interview point: page.route() gives you four distinct moves and they are often
confused in interviews -
  route.fulfill()   - answer the request yourself; the server is never hit (mocking)
  route.fallback()/
  route.continue_() - let it through, optionally with a changed url/headers/body
  route.abort()     - fail the request, which is how you simulate a dead dependency
and separately page.on("request"/"response") *observes* without intercepting.

test_Network1.py / test_Network2.py already cover fulfill and continue_ against the
rahulshettyacademy app. This file isolates the remaining moves and keeps them
backend-independent so the assertions cannot drift with someone else's test data.
"""
import pytest
from playwright.sync_api import Page, expect

BASE = "https://the-internet.herokuapp.com"


@pytest.mark.api
def test_mock_json_endpoint_with_fulfill(page: Page):
    page.goto(f"{BASE}/")

    # Nothing serves /api/orders - the mock is the entire implementation.
    page.route(
        "**/api/orders",
        lambda route: route.fulfill(
            status=200,
            content_type="application/json",
            body='{"orders": [{"id": "ORD-1", "total": 42}], "message": "ok"}',
        ),
    )

    result = page.evaluate("async () => (await fetch('/api/orders')).json()")
    assert result["message"] == "ok"
    assert result["orders"][0]["id"] == "ORD-1"


@pytest.mark.api
def test_simulate_server_error(page: Page):
    """How you test the UI's error branch without asking anyone to break the backend."""
    page.goto(f"{BASE}/")
    page.route("**/api/orders", lambda route: route.fulfill(status=500, body="boom"))

    status = page.evaluate("async () => (await fetch('/api/orders')).status")
    assert status == 500


@pytest.mark.api
def test_modify_a_real_response_body(page: Page):
    def rewrite(route):
        response = route.fetch()           # fetch the genuine response first
        body = response.text().replace("A/B Test", "Intercepted Heading")
        route.fulfill(response=response, body=body)

    page.route(f"{BASE}/abtest", rewrite)
    page.goto(f"{BASE}/abtest")
    # contain, not have: the real heading is "A/B Test Variation 1" / "No A/B Test",
    # so only the substring we rewrote is predictable.
    expect(page.locator("h3")).to_contain_text("Intercepted Heading")


@pytest.mark.api
def test_block_images_with_abort(page: Page):
    blocked = []

    def block(route, request):
        blocked.append(request.url)
        route.abort()

    page.route("**/*.{png,jpg,jpeg,gif}", block)
    page.goto(f"{BASE}/hovers")

    expect(page.locator("div.figure")).to_have_count(3)
    assert blocked, "expected at least one image request to be blocked"
    # A blocked image never decodes, so the browser reports zero intrinsic width.
    widths = page.eval_on_selector_all("div.figure img", "els => els.map(e => e.naturalWidth)")
    assert all(w == 0 for w in widths)


@pytest.mark.api
def test_abort_surfaces_a_net_error(page: Page):
    """Produces the net::ERR_* signature the failure-triage agent recognises."""
    page.goto(f"{BASE}/")
    page.route("**/api/orders", lambda route: route.abort("connectionrefused"))

    error = page.evaluate(
        "async () => { try { await fetch('/api/orders'); return null } "
        "catch (e) { return e.message } }"
    )
    assert error is not None


@pytest.mark.api
def test_wait_for_a_specific_response(page: Page):
    with page.expect_response(lambda r: r.url.endswith("/login") and r.status == 200) as info:
        page.goto(f"{BASE}/login")
    response = info.value

    assert response.ok
    assert "text/html" in response.header_value("content-type")


@pytest.mark.api
def test_observe_traffic_without_intercepting(page: Page):
    requests, responses = [], []
    page.on("request", lambda r: requests.append((r.method, r.url)))
    page.on("response", lambda r: responses.append((r.status, r.url)))

    page.goto(f"{BASE}/login")
    expect(page.locator("h2")).to_have_text("Login Page")

    assert ("GET", f"{BASE}/login") in requests
    assert any(status == 200 for status, _ in responses)
