import pytest


def pytest_addoption(parser):
    parser.addoption(
        "--browser_name", action="store", default="chrome", help="browser selection"
    )
    parser.addoption(
        "--url_name", action="store", default="https://rahulshettyacademy.com/client", help="server selection"
    )

@pytest.fixture
def browserInstance(playwright, request):
    browser_name = request.config.getoption("browser_name")
    url_name = request.config.getoption("url_name")
    if browser_name == "chrome":
        browser = playwright.chromium.launch(headless=False)
    elif browser_name == "firefox":
        browser = playwright.firefox.launch(headless=False)

    context = browser.new_context()
    page = context.new_page()
    #page.goto(url_name)
    yield page
    context.close()
    browser.close()
#2 times, 1st run opened browser and completed, homepage


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()

    # only when the test body failed, and only if it used a browser page
    if report.when != "call" or report.passed:
        return
    page = item.funcargs.get("page")
    if page is None:
        return

    try:
        outline = page.locator("body").aria_snapshot()
        item.user_properties.append(("aria_snapshot", outline))
    except Exception:
        pass  # the page may already be closed; never let this hide the real failure