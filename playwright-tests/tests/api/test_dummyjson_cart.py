import pytest
from playwright.sync_api import Playwright


@pytest.mark.api
def test_login_then_add_to_cart(playwright: Playwright):
    api = playwright.request.new_context(base_url="https://dummyjson.com")

    # 1. log in and keep the user id and token from the response
    login = api.post("/auth/login", data={"username": "emilys", "password": "emilyspass"})
    assert login.ok, f"Login failed: {login.status} {login.text()}"
    user_id = login.json()["id"]
    token = login.json()["accessToken"]

    # 2. look up a real product to put in the cart
    product = api.get("/products/1").json()

    # 3. add 2 of that product to a new cart for this user
    response = api.post(
        "/carts/add",
        headers={"Authorization": f"Bearer {token}"},
        data={"userId": user_id, "products": [{"id": product["id"], "quantity": 2}]},
    )
    assert response.status == 201
    cart = response.json()

    # 4. check the cart: right user, one line, quantity 2, total = price x quantity
    assert cart["userId"] == user_id
    assert cart["totalProducts"] == 1
    assert cart["totalQuantity"] == 2
    line = cart["products"][0]
    assert line["id"] == product["id"]
    assert line["quantity"] == 2
    assert line["total"] == pytest.approx(product["price"] * 2, abs=0.01)

    api.dispose()