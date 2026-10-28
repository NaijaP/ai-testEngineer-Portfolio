from playwright.sync_api import Playwright
from utils.credentials import valid_user

ordersPayLoad = {"orders": [{"country": "India", "productOrderedId": "6960eae1c941646b7a8b3ed3"}]}


class APIUtils:

    def getToken(self, playwright: Playwright):
        user = valid_user()
        api_request_context = playwright.request.new_context(base_url="https://rahulshettyacademy.com")
        response = api_request_context.post("/api/ecom/auth/login",
                                            data={"userEmail": user["userEmail"], "userPassword": user["userPassword"]})
        assert response.ok, f"Login failed: {response.status} {response.text()}"
        print(response.json())
        responseBody = response.json()
        return responseBody["token"]

    def createOrder(self, playwright: Playwright):
        token = self.getToken(playwright)
        api_request_context = playwright.request.new_context(base_url="https://rahulshettyacademy.com")
        response = api_request_context.post("/api/ecom/order/create-order",
                                            data=ordersPayLoad,
                                            headers={"Authorization": token,
                                                     "Content-Type": "application/json"
                                                     })
        print(response.json())
        response_body = response.json()
        print("responseBody is ***", response_body)
        orderId = response_body["orders"][0]
        print("orderId is ***", orderId)
        return orderId
