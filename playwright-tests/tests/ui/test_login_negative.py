import pytest
from playwright.sync_api import Page, expect

from pageObjects.login import LoginPage
from utils.credentials import invalid_user
from utils.credentials import invalid_user, valid_user


@pytest.mark.ui
def test_wrong_password_shows_error(page: Page):
    user = invalid_user()
    login_page = LoginPage(page)
    login_page.navigate()

    # try to log in with a wrong password
    login_page.login(user["userEmail"], user["userPassword"])

    # an error message appears and we are still on the login page
    expect(page.get_by_text("Incorrect email or password")).to_be_visible()
    expect(page).to_have_url("https://rahulshettyacademy.com/client/#/auth/login")
    expect(page.get_by_role("button", name="Login")).to_be_visible()

@pytest.mark.ui
@pytest.mark.parametrize("email, password, expected_error", [
    ("", "", "*Email is required"),
    (valid_user()["userEmail"], "", "*Password is required"),
    ("", valid_user()["userPassword"], "*Email is required"),
], ids=["both-empty", "password-empty", "email-empty"])

def test_empty_fields_show_validation(page: Page, email, password, expected_error):
    login_page = LoginPage(page)
    login_page.navigate()

    # submit the form with a field (or both) left empty
    login_page.login(email, password)

    # a validation message appears and we never leave the login page
    expect(page.get_by_text(expected_error)).to_be_visible()
    expect(page).to_have_url("https://rahulshettyacademy.com/client/#/auth/login")