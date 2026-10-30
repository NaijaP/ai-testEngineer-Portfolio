import pytest
from playwright.sync_api import Page, expect

from saucedemo_pages import SauceLoginPage
from utils.credentials import saucedemo_user

PRODUCT = "Sauce Labs Backpack"


@pytest.mark.ui
@pytest.mark.mcp_generated
@pytest.mark.smoke
def test_checkout_one_product_happy_path(page: Page):
    user = saucedemo_user()
    login_page = SauceLoginPage(page)
    login_page.navigate()

    # log in and land on the products page with an empty cart
    inventory_page = login_page.login(user["username"], user["password"])
    expect(page).to_have_url("https://www.saucedemo.com/inventory.html")
    expect(page.get_by_text("Products", exact=True)).to_be_visible()
    expect(page.get_by_role("button", name="Cart, empty")).to_be_visible()

    # add the backpack: its button turns into "Remove" and the cart shows 1 item
    inventory_page.addToCart(PRODUCT)
    card = inventory_page.productCard(PRODUCT)
    expect(card.get_by_role("button", name="Remove")).to_be_visible()
    expect(page.get_by_role("button", name="Cart, 1 items")).to_be_visible()

    # open the cart: only the backpack is in it, at its listed price
    cart_page = inventory_page.openCart()
    expect(page).to_have_url("https://www.saucedemo.com/cart.html")
    expect(page.locator('[data-test="inventory-item"]')).to_have_count(1)
    expect(page.get_by_text(PRODUCT)).to_be_visible()
    expect(page.get_by_text("$29.99")).to_be_visible()

    # go to checkout and fill in the shipping details
    checkout_info_page = cart_page.checkout()
    expect(page).to_have_url("https://www.saucedemo.com/checkout-step-one.html")
    expect(page.get_by_text("Checkout: Your Information")).to_be_visible()
    overview_page = checkout_info_page.fillInfoAndContinue("Test", "User", "560001")

    # the overview lists the backpack and the totals add up
    expect(page).to_have_url("https://www.saucedemo.com/checkout-step-two.html")
    expect(page.get_by_text("Checkout: Overview")).to_be_visible()
    expect(page.get_by_text(PRODUCT)).to_be_visible()
    item_total = overview_page.amount("Item total")
    tax = overview_page.amount("Tax")
    total = overview_page.amount("Total")
    assert round(item_total + tax, 2) == total

    # finish the order: confirmation is shown and the cart is empty again
    overview_page.finish()
    expect(page).to_have_url("https://www.saucedemo.com/checkout-complete.html")
    expect(page.get_by_role("heading", name="Thank you for your order!")).to_be_visible()
    expect(page.get_by_role("button", name="Cart, empty")).to_be_visible()
