Feature: Order Transaction
  As a registered customer
  I want to see my placed order in my order history
  So that I can confirm it was recorded

  Scenario Outline: A placed order shows its confirmation in the order details
    Given a registered customer <email> with an existing order
    And the customer is on the login page
    When the customer logs in
    And opens the orders page
    And opens the order details
    Then the order confirmation message is displayed

    Examples:
      | email                     |
      | naijaplaywright@gmail.com |