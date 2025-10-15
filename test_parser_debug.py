"""
Debug script for testing the multi-question parser
"""
import sys
sys.path.insert(0, 'D:\\learning\\new-sql-generator')

from app.services.sql_generator import SQLGeneratorService

# Test the problematic question
question = """generate on the first row top 5 defects for inspection schedules in last one month, top 5 designcodes of inspection schedules and do not include ALL, the 2nd row should have counts of schedules based on type exclude null, get inspection schedules count by vendor name with more than 100 count and the row 3rd get number of schedules of type inspection month wise for year 2025"""

# Initialize generator (we don't need the full setup, just the parser)
generator = SQLGeneratorService(
    openai_api_key="dummy_key"
)

# Parse the question
parsed = generator.parse_multi_questions(question)

print("=" * 80)
print("ORIGINAL QUESTION:")
print("=" * 80)
print(question)
print()

print("=" * 80)
print(f"PARSED RESULTS ({len(parsed)} questions found):")
print("=" * 80)
for i, item in enumerate(parsed, 1):
    print(f"\n{i}. Row ID: {item['row_id']}")
    print(f"   Question: {item['question']}")
    print()
