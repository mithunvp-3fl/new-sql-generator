"""
Comprehensive test suite for the multi-question parser
Tests various edge cases and patterns
"""
import sys
sys.path.insert(0, 'D:\\learning\\new-sql-generator')

from app.services.sql_generator import SQLGeneratorService

# Initialize generator
generator = SQLGeneratorService(openai_api_key="dummy_key")

# Test cases
test_cases = [
    {
        "name": "User's complex question with 'the row 3rd' pattern",
        "input": "generate on the first row top 5 defects for inspection schedules in last one month, top 5 designcodes of inspection schedules and do not include ALL, the 2nd row should have counts of schedules based on type exclude null, get inspection schedules count by vendor name with more than 100 count and the row 3rd get number of schedules of type inspection month wise for year 2025",
        "expected_count": 3,
        "expected_row_ids": ["row1", "row2", "row3"]
    },
    {
        "name": "Standard format: first row, second row, third row",
        "input": "first row show all users, second row count orders, third row get products",
        "expected_count": 3,
        "expected_row_ids": ["row1", "row2", "row3"]
    },
    {
        "name": "Numeric ordinals: 1st row, 2nd row, 3rd row",
        "input": "1st row list products with price > 100, 2nd row sum revenue, 3rd row average sales",
        "expected_count": 3,
        "expected_row_ids": ["row1", "row2", "row3"]
    },
    {
        "name": "Simple format: row1, row2, row3",
        "input": "row1 get all schedules, row2 count defects, row3 sum totals",
        "expected_count": 3,
        "expected_row_ids": ["row1", "row2", "row3"]
    },
    {
        "name": "Format with 'row 1', 'row 2', 'row 3'",
        "input": "row 1 show users, row 2 count items, row 3 get revenue",
        "expected_count": 3,
        "expected_row_ids": ["row1", "row2", "row3"]
    },
    {
        "name": "Questions with commas inside",
        "input": "first row show users with name, email, status, and age, second row count orders by month, year, category",
        "expected_count": 2,
        "expected_row_ids": ["row1", "row2"]
    },
    {
        "name": "Mixed formats",
        "input": "first row get data, 2nd row calculate sum, row 3 show results",
        "expected_count": 3,
        "expected_row_ids": ["row1", "row2", "row3"]
    },
    {
        "name": "With 'should have' phrase",
        "input": "row1 show data, the 2nd row should have counts, row 3 will have totals",
        "expected_count": 3,
        "expected_row_ids": ["row1", "row2", "row3"]
    },
]

print("=" * 100)
print("COMPREHENSIVE MULTI-QUESTION PARSER TEST SUITE")
print("=" * 100)

passed = 0
failed = 0

for test in test_cases:
    print(f"\n{'='*100}")
    print(f"TEST: {test['name']}")
    print(f"{'='*100}")
    print(f"Input: {test['input'][:100]}...")

    parsed = generator.parse_multi_questions(test['input'])

    # Check if expected count matches
    if len(parsed) == test['expected_count']:
        print(f"[PASS] Count matches: {len(parsed)}")
        count_match = True
    else:
        print(f"[FAIL] Count mismatch: Expected {test['expected_count']}, got {len(parsed)}")
        count_match = False

    # Check if row IDs match
    actual_row_ids = [q['row_id'] for q in parsed]
    if actual_row_ids == test['expected_row_ids']:
        print(f"[PASS] Row IDs match: {actual_row_ids}")
        id_match = True
    else:
        print(f"[FAIL] Row ID mismatch: Expected {test['expected_row_ids']}, got {actual_row_ids}")
        id_match = False

    # Show parsed questions
    print("\nParsed questions:")
    for i, item in enumerate(parsed, 1):
        question_preview = item['question'][:80] + "..." if len(item['question']) > 80 else item['question']
        print(f"  {i}. [{item['row_id']}] {question_preview}")

    # Test result
    if count_match and id_match:
        print("\n[PASS] TEST PASSED")
        passed += 1
    else:
        print("\n[FAIL] TEST FAILED")
        failed += 1

print(f"\n{'='*100}")
print(f"SUMMARY: {passed} passed, {failed} failed out of {len(test_cases)} tests")
print(f"{'='*100}")
