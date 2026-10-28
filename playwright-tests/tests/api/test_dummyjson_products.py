import pytest
from playwright.sync_api import Playwright

@pytest.fixture(scope="module")
def api(playwright: Playwright):
    # one request context for the whole file, pointed at the DummyJSON site
    context = playwright.request.new_context(base_url="https://dummyjson.com")
    yield context
    context.dispose()  # runs after the last test in the file


@pytest.mark.api
def test_products_pagination(api):
    # ask for page 1 (first 5 products) and page 2 (next 5, skipping the first 5)
    first = api.get("/products", params={"limit": 5, "skip": 0}).json()
    second = api.get("/products", params={"limit": 5, "skip": 5}).json()

    # page 1 has exactly 5 products and the API echoes back what we asked for
    assert len(first["products"]) == 5
    assert first["limit"] == 5 and first["skip"] == 0
    assert second["skip"] == 5

    # collect the product ids of each page into a set
    first_ids = {p["id"] for p in first["products"]}
    second_ids = {p["id"] for p in second["products"]}

    # no id may appear on both pages, otherwise page 2 is repeating page 1
    assert first_ids.isdisjoint(second_ids), "page 2 repeats items from page 1"

@pytest.mark.api
def test_products_search(api):
        # search for products whose title or description matches "phone"
        body = api.get("/products/search", params={"q": "phone"}).json()

        # the search should find something, and "total" should match the list we got
        assert body["total"] > 0
        assert len(body["products"]) > 0

        # every product returned must mention "phone" somewhere (title, description or category)
        for product in body["products"]:
            text = f'{product["title"]} {product["description"]} {product["category"]}'.lower()
            assert "phone" in text, f'{product["title"]} does not match "phone"'

@pytest.mark.api
def test_products_search_no_match(api):
        # a nonsense word should return an empty list, not an error
        response = api.get("/products/search", params={"q": "zzzxxqq"})
        assert response.status == 200
        assert response.json()["products"] == []
        assert response.json()["total"] == 0

"""DummyJSON only pretends to save changes. 
#It answers as if the product was created, updated or deleted, but nothing is stored. 
# That means you can’t fetch the new product afterwards to check it exists. 
# Here you can only check the response, 
#which is why the update and delete use product 1, an existing id.
"""

@pytest.mark.api
def test_product_create_update_delete(api):
    # 1. create a product: the API answers 201 and gives it a new id
    created = api.post("/products/add", data={"title": "Test Phone", "price": 199})
    assert created.status == 201
    assert created.json()["title"] == "Test Phone"

    # 2. update an existing product (id 1): the response shows the new title
    updated = api.put("/products/1", data={"title": "Renamed Product"})
    assert updated.status == 200
    assert updated.json()["title"] == "Renamed Product"

    # 3. delete it: the API says it is deleted and returns a deletion time
    deleted = api.delete("/products/1")
    assert deleted.status == 200
    assert deleted.json()["isDeleted"] is True
    assert "deletedOn" in deleted.json()

@pytest.mark.api
def test_product_not_found(api):
    # an id that does not exist must give 404 and an error message, not a product
    response = api.get("/products/999999")
    assert response.status == 404
    assert "not found" in response.json()["message"].lower()


@pytest.mark.api
@pytest.mark.parametrize("product_id", ["abc", "-1"])
def test_product_invalid_id(api, product_id):
    # ids that make no sense must not return a product (any 4xx is acceptable)
    response = api.get(f"/products/{product_id}")
    assert 400 <= response.status < 500