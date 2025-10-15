"""
Quick test to verify the multi-question parser works correctly
"""

from app.services.sql_generator import SQLGeneratorService

def test_parser():
    """Test the parse_multi_questions method"""

    # Initialize service (we don't need the API key for parsing)
    generator = SQLGeneratorService(
        openai_api_key="dummy",
        model="gpt-4"
    )

    print("=" * 80)
    print("Testing Multi-Question Parser")
    print("=" * 80)

    # Test 1: Natural language with commas in questions
    test1 = "first row show me all products with name, price, and status, second row count orders by month, year, third row get top customers"
    print(f"\nTest 1: Natural language with commas")
    print(f"Input: {test1}")
    result1 = generator.parse_multi_questions(test1)
    print("Output:")
    for item in result1:
        print(f"  {item['row_id']}: {item['question']}")

    # Test 2: Numeric ordinals
    test2 = "1st row show products where price > 100, status = active, 2nd row sum revenue, 3rd row count defects by status, priority"
    print(f"\nTest 2: Numeric ordinals (1st, 2nd, 3rd)")
    print(f"Input: {test2}")
    result2 = generator.parse_multi_questions(test2)
    print("Output:")
    for item in result2:
        print(f"  {item['row_id']}: {item['question']}")

    # Test 3: Simple row numbers
    test3 = "row1 get schedules, row2 count audits by date, status, category, row3 show monthly summary"
    print(f"\nTest 3: Simple row numbers (row1, row2, row3)")
    print(f"Input: {test3}")
    result3 = generator.parse_multi_questions(test3)
    print("Output:")
    for item in result3:
        print(f"  {item['row_id']}: {item['question']}")

    # Test 4: Mixed formats
    test4 = "first row show users, 2nd row count orders with amount > 100, total > 500, row3 get products"
    print(f"\nTest 4: Mixed formats")
    print(f"Input: {test4}")
    result4 = generator.parse_multi_questions(test4)
    print("Output:")
    for item in result4:
        print(f"  {item['row_id']}: {item['question']}")

    # Test 5: No row markers (should return single question)
    test5 = "show me all the products with their prices, categories, and ratings"
    print(f"\nTest 5: No row markers")
    print(f"Input: {test5}")
    result5 = generator.parse_multi_questions(test5)
    print("Output:")
    for item in result5:
        print(f"  {item['row_id']}: {item['question']}")

    # Test 6: Complex questions with many commas
    test6 = "first row list users where status = active, role = admin, created_at > 2024, second row aggregate sales by product, category, region, month, third row find orders with amount > 1000, status = completed, payment_method = credit"
    print(f"\nTest 6: Complex questions with many commas")
    print(f"Input: {test6}")
    result6 = generator.parse_multi_questions(test6)
    print("Output:")
    for item in result6:
        print(f"  {item['row_id']}: {item['question']}")

    print("\n" + "=" * 80)
    print("All parser tests completed!")
    print("=" * 80)

if __name__ == "__main__":
    test_parser()
