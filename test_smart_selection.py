"""
Test script for smart table selection feature
"""

from app.utils.smart_schema_selector import SmartSchemaSelector

# Simulate a database with many tables
sample_tables = [
    "users", "customers", "orders", "order_items", "products",
    "categories", "payments", "invoices", "shipping_addresses",
    "reviews", "ratings", "inventory", "suppliers", "warehouses",
    "employees", "departments", "salaries", "transactions",
    "audit_logs", "sessions", "notifications", "emails",
    "discounts", "coupons", "wishlists", "shopping_cart"
]

print("="*80)
print("Smart Table Selection - Test Cases")
print("="*80)
print(f"\nTotal tables in database: {len(sample_tables)}")
print(f"Tables: {', '.join(sample_tables)}\n")

# Test cases
test_questions = [
    ("Show all active users", ["users"]),
    ("Count total orders", ["orders"]),
    ("Get customer information", ["customers"]),
    ("Show orders with customer names", ["orders", "customers"]),
    ("List all products in each category", ["products", "categories"]),
    ("Find products with low inventory", ["products", "inventory"]),
    ("Show user reviews and ratings", ["users", "reviews", "ratings"]),
    ("Get pending payments and invoices", ["payments", "invoices"]),
    ("List employees by department", ["employees", "departments"]),
    ("Show shipping addresses for orders", ["orders", "shipping_addresses"]),
    ("Get product suppliers from warehouses", ["products", "suppliers", "warehouses"]),
    ("Show user shopping cart items", ["users", "shopping_cart"]),
]

selector = SmartSchemaSelector(sample_tables)

print("="*80)
print("Testing Smart Selection")
print("="*80)

for i, (question, expected) in enumerate(test_questions, 1):
    print(f"\n{i}. Question: \"{question}\"")

    selected = selector.select_relevant_tables(question, max_tables=5)

    print(f"   Expected tables: {', '.join(expected)}")
    print(f"   Selected tables: {', '.join(selected)}")

    # Check if expected tables are in selected
    expected_set = set(expected)
    selected_set = set(selected)

    if expected_set.issubset(selected_set):
        print(f"   Result: [PASS] All expected tables included")
    else:
        missing = expected_set - selected_set
        print(f"   Result: [PARTIAL] Missing: {', '.join(missing)}")

    print(f"   Reduction: {len(sample_tables)} -> {len(selected)} tables ({len(selected)/len(sample_tables)*100:.1f}%)")

print("\n" + "="*80)
print("Summary")
print("="*80)
print(f"Total database tables: {len(sample_tables)}")
print(f"Average tables selected: {sum(len(selector.select_relevant_tables(q, max_tables=5)) for q, _ in test_questions) / len(test_questions):.1f}")
print(f"Token reduction: ~{(1 - sum(len(selector.select_relevant_tables(q, max_tables=5)) for q, _ in test_questions) / len(test_questions) / len(sample_tables)) * 100:.1f}%")
print("\nSmart selection significantly reduces:")
print("  - Token usage (fewer tables sent to OpenAI)")
print("  - Response time (smaller context)")
print("  - Cost (fewer tokens = lower price)")
print("  - Noise (only relevant tables improve accuracy)")
