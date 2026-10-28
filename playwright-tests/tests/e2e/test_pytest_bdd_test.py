import pytest
from pytest_bdd import given, when, then, parsers, scenarios

from pageObjects.login import LoginPage
from utils.apiBaseFramework import APIUtils
from utils.credentials import user_by_email

scenarios('orderTransaction.feature')


@pytest.fixture
def shared_data():
    return {}


@given(parsers.parse('a registered customer {email} with an existing order'))
def place_item_order(playwright, email, shared_data):
    user = user_by_email(email)
    api_utils = APIUtils()
    shared_data['order_id'] = api_utils.createOrder(playwright, user)
    shared_data['user'] = user


@given('the customer is on the login page')
def customer_on_login_page(browserInstance, shared_data):
    loginPage = LoginPage(browserInstance)
    loginPage.navigate()
    shared_data['login_page'] = loginPage


@when('the customer logs in')
def customer_logs_in(shared_data):
    loginPage = shared_data['login_page']
    user = shared_data['user']
    shared_data['dashboard_page'] = loginPage.login(user["userEmail"], user["userPassword"])


@when('opens the orders page')
def opens_orders_page(shared_data):
    dashboardPage = shared_data['dashboard_page']
    shared_data['orderHistory_page'] = dashboardPage.selectOrdersNavLink()


@when('opens the order details')
def opens_order_details(shared_data):
    orderHistoryPage = shared_data['orderHistory_page']
    shared_data['orderDetails_page'] = orderHistoryPage.selectOrder(shared_data['order_id'])


@then('the order confirmation message is displayed')
def order_confirmation_displayed(shared_data):
    shared_data['orderDetails_page'].verifyOrderMessage()