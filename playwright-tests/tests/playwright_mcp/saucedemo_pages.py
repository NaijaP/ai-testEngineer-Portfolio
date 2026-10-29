import re


class SauceLoginPage:

    def __init__(self, page):
        self.page = page

    def navigate(self):
        self.page.goto("https://www.saucedemo.com/")

    def login(self, username, password):
        # the inputs have no label, only a placeholder
        self.page.get_by_placeholder("Username").fill(username)
        self.page.get_by_placeholder("Password").fill(password)
        self.page.get_by_role("button", name="Login").click()
        inventoryPage = InventoryPage(self.page)
        return inventoryPage


class InventoryPage:

    def __init__(self, page):
        self.page = page

    def productCard(self, productName):
        # every card has an "Add to cart" button, so scope to one card first
        return self.page.locator('[data-test="inventory-item"]').filter(has_text=productName)

    def addToCart(self, productName):
        self.productCard(productName).get_by_role("button", name="Add to cart").click()
        return self

    def openCart(self):
        self.page.locator('[data-test="shopping-cart-link"]').click()
        cartPage = CartPage(self.page)
        return cartPage


class CartPage:

    def __init__(self, page):
        self.page = page

    def checkout(self):
        self.page.get_by_role("button", name="Checkout").click()
        checkoutInfoPage = CheckoutInfoPage(self.page)
        return checkoutInfoPage


class CheckoutInfoPage:

    def __init__(self, page):
        self.page = page

    def fillInfoAndContinue(self, firstName, lastName, postalCode):
        self.page.get_by_label("First Name").fill(firstName)
        self.page.get_by_label("Last Name").fill(lastName)
        self.page.get_by_label("Zip/Postal Code").fill(postalCode)
        self.page.get_by_role("button", name="Continue").click()
        checkoutOverviewPage = CheckoutOverviewPage(self.page)
        return checkoutOverviewPage


class CheckoutOverviewPage:

    def __init__(self, page):
        self.page = page

    def amount(self, label):
        # reads e.g. "Tax: $2.40" and returns 2.40
        text = self.page.get_by_text(re.compile(rf"^{label}: \$")).inner_text()
        return float(text.split("$")[1])

    def finish(self):
        self.page.get_by_role("button", name="Finish").click()
        checkoutCompletePage = CheckoutCompletePage(self.page)
        return checkoutCompletePage


class CheckoutCompletePage:

    def __init__(self, page):
        self.page = page
