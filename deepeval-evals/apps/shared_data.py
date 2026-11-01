"""
shared_data.py
==============
Fake in-memory data used by the support agent and the chatbot.
One copy here, so the systems under test (and the goldens) cannot drift apart.
"""

ORDERS = {
    "ORD-1042": {"status": "Shipped",    "eta": "2026-05-13", "category": "electronics"},
    "ORD-2099": {"status": "Delivered",  "eta": "2026-05-08", "category": "clothing"},
    "ORD-7777": {"status": "Processing", "eta": "2026-05-15", "category": "food"},
}

REFUND_POLICIES = {
    "electronics": "Electronics can be returned within 15 days, unopened.",
    "clothing":    "Clothing can be returned within 30 days with tags attached.",
    "food":        "Food items are non-returnable for safety reasons.",
    "furniture":   "Furniture can be returned within 30 days if unassembled.",
}
