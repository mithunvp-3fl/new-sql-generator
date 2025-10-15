"""
Test script to demonstrate different ways to restructure the multi-question request
"""
import sys
sys.path.insert(0, 'D:\\learning\\new-sql-generator')

from app.services.sql_generator import SQLGeneratorService

# Initialize generator
generator = SQLGeneratorService(openai_api_key="dummy_key")

print("=" * 100)
print("ORIGINAL QUESTION (PROBLEMATIC)")
print("=" * 100)

original = """generate on the first row top 5 defects for inspection schedules in last one month, top 5 designcodes of inspection schedules and do not include ALL, the 2nd row should have counts of schedules based on type exclude null, get inspection schedules count by vendor name with more than 100 count and the row 3rd get number of schedules of type inspection month wise for year 2025"""

print(f"Input: {original}\n")
parsed = generator.parse_multi_questions(original)
print(f"Parsed into {len(parsed)} rows:\n")
for i, item in enumerate(parsed, 1):
    print(f"{i}. [{item['row_id']}]")
    print(f"   {item['question']}\n")

print("\n" + "=" * 100)
print("OPTION 1: SPLIT INTO 5 SEPARATE ROWS (RECOMMENDED)")
print("=" * 100)
print("Clearest approach - each query gets its own row with clean results\n")

option1 = """first row show top 5 defects for inspection schedules in last month excluding ALL, second row show top 5 designcodes for inspection schedules in last month excluding ALL, third row count schedules by type excluding null values, fourth row count inspection schedules by vendor name where count is greater than 100, fifth row show monthly inspection schedule counts for year 2025"""

print(f"Input: {option1}\n")
parsed = generator.parse_multi_questions(option1)
print(f"Parsed into {len(parsed)} rows:\n")
for i, item in enumerate(parsed, 1):
    print(f"{i}. [{item['row_id']}]")
    print(f"   {item['question']}\n")

print("\n" + "=" * 100)
print("OPTION 2: GROUPING RELATED QUERIES (4 ROWS)")
print("=" * 100)
print("Combines defects and designcodes into one query using both columns\n")

option2 = """first row show inspection schedules from last month with their defect type and designcode excluding ALL values, second row count schedules grouped by type excluding null, third row count inspection schedules grouped by vendor name having count greater than 100, fourth row show inspection schedule counts by month for year 2025"""

print(f"Input: {option2}\n")
parsed = generator.parse_multi_questions(option2)
print(f"Parsed into {len(parsed)} rows:\n")
for i, item in enumerate(parsed, 1):
    print(f"{i}. [{item['row_id']}]")
    print(f"   {item['question']}\n")

print("\n" + "=" * 100)
print("OPTION 3: SIMPLIFIED WITH FOCUS (3 ROWS)")
print("=" * 100)
print("Focuses on the most important metrics only\n")

option3 = """first row show top 10 defects and designcodes for inspection schedules from last month excluding ALL, second row show schedule statistics by type and vendor with counts, third row show monthly inspection trends for 2025"""

print(f"Input: {option3}\n")
parsed = generator.parse_multi_questions(option3)
print(f"Parsed into {len(parsed)} rows:\n")
for i, item in enumerate(parsed, 1):
    print(f"{i}. [{item['row_id']}]")
    print(f"   {item['question']}\n")

print("\n" + "=" * 100)
print("OPTION 4: VERY EXPLICIT (6 ROWS)")
print("=" * 100)
print("Maximum clarity - one metric per row\n")

option4 = """row1 get top 5 defect types for inspection schedules from last month exclude defecttype ALL, row2 get top 5 design codes for inspection schedules from last month exclude designcode ALL, row3 count inspection schedules grouped by schedule type exclude null types, row4 count inspection schedules grouped by vendor name where total count exceeds 100, row5 count inspection schedules by month for year 2025, row6 show schedule summary statistics"""

print(f"Input: {option4}\n")
parsed = generator.parse_multi_questions(option4)
print(f"Parsed into {len(parsed)} rows:\n")
for i, item in enumerate(parsed, 1):
    print(f"{i}. [{item['row_id']}]")
    print(f"   {item['question']}\n")

print("\n" + "=" * 100)
print("RECOMMENDATION")
print("=" * 100)
print("""
Choose based on your needs:

✓ OPTION 1 (5 rows): Best for dashboard with 5 separate charts/widgets
  - Each query returns focused data
  - Easy to visualize independently
  - Clean separation of concerns

✓ OPTION 2 (4 rows): Good if you want defects + designcodes in one view
  - Row 1 returns combined data (may be large)
  - Harder to create "top 5" for each
  - Better for detailed analysis table

✓ OPTION 3 (3 rows): Best for executive summary
  - Combines related metrics
  - Fewer API calls
  - May return more complex data structures

✓ OPTION 4 (6 rows): Best for maximum flexibility
  - Most granular control
  - Can add/remove rows easily
  - Each chart is independent

For your use case (dashboard with multiple widgets), I recommend OPTION 1.
""")
