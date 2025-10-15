# Multi-Question Parser Improvements

## Summary

The multi-question parser has been significantly enhanced to handle complex natural language patterns, including edge cases and non-standard row identifier formats.

## Problem

The original parser was failing on the following user question:

```
generate on the first row top 5 defects for inspection schedules in last one month,
top 5 designcodes of inspection schedules and do not include ALL,
the 2nd row should have counts of schedules based on type exclude null,
get inspection schedules count by vendor name with more than 100 count
and the row 3rd get number of schedules of type inspection month wise for year 2025
```

**Issues identified:**
1. Pattern `row 3rd` (reverse ordinal) was not recognized
2. Phrases like "the 2nd row" with leading "the" were handled incorrectly
3. Connecting phrases like ", and the" between questions were included in question text
4. Descriptive phrases like "should have" after row identifiers were not removed

## Solution

### 1. Enhanced Row Pattern Recognition

**Before:**
```python
r'\brow\s*(\d+)\b',  # Only matched: row1, row 1
```

**After:**
```python
r'\brow\s*(\d+)(st|nd|rd|th)?\b',  # Matches: row1, row 1, row 3rd, row 2nd, row 1st
```

### 2. Improved Row Number Extraction

Added logic to handle reverse ordinal patterns:

```python
# Check for "row 3rd", "row 2nd", "row 1st" format
row_ordinal_match = re.search(r'row\s*(\d+)(st|nd|rd|th)?', matched_text)
if row_ordinal_match:
    row_num = int(row_ordinal_match.group(1))
```

### 3. Smart Text Cleanup

**Leading phrase removal:**
```python
# Remove phrases like "should have", "should be", "will have", "will be"
question = re.sub(r'^(should\s+have\s+|should\s+be\s+|will\s+have\s+|will\s+be\s+)',
                  '', question, flags=re.IGNORECASE)
```

**Trailing phrase removal:**
```python
# Remove connecting words and articles at end
question = re.sub(r'\s+(and|or)\s+the\s*$', '', question, flags=re.IGNORECASE)
question = re.sub(r',\s*the\s*$', '', question, flags=re.IGNORECASE)
question = re.sub(r'\s+(and|or)\s*$', '', question, flags=re.IGNORECASE)
```

## Supported Patterns

The parser now supports all of these formats:

### Standard Patterns
- `first row`, `second row`, `third row` ... `tenth row`
- `1st row`, `2nd row`, `3rd row` ... `10th row`
- `row 1`, `row 2`, `row 3`
- `row1`, `row2`, `row3`

### New Patterns
- `row 1st`, `row 2nd`, `row 3rd` (reverse ordinals)
- `on the first row` (with leading articles)
- `the 2nd row` (with leading articles)
- `and the row 3rd` (with connecting words and articles)

### Natural Language Variations
- `the first row should have ...` → extracts "..." as the question
- `row2 will be ...` → extracts "..." as the question
- `first row show data, and the second row count items` → properly splits at row boundaries

## Test Results

All comprehensive tests pass:

```
====================================================================================================
SUMMARY: 8 passed, 0 failed out of 8 tests
====================================================================================================
```

Test cases include:
1. User's complex question with 'the row 3rd' pattern ✓
2. Standard format: first row, second row, third row ✓
3. Numeric ordinals: 1st row, 2nd row, 3rd row ✓
4. Simple format: row1, row2, row3 ✓
5. Format with 'row 1', 'row 2', 'row 3' ✓
6. Questions with commas inside ✓
7. Mixed formats ✓
8. With 'should have' phrase ✓

## Example Parsing Results

### Input
```
generate on the first row top 5 defects for inspection schedules in last one month,
top 5 designcodes of inspection schedules and do not include ALL,
the 2nd row should have counts of schedules based on type exclude null,
get inspection schedules count by vendor name with more than 100 count
and the row 3rd get number of schedules of type inspection month wise for year 2025
```

### Output
```json
[
  {
    "row_id": "row1",
    "question": "top 5 defects for inspection schedules in last one month, top 5 designcodes of inspection schedules and do not include ALL"
  },
  {
    "row_id": "row2",
    "question": "counts of schedules based on type exclude null, get inspection schedules count by vendor name with more than 100 count"
  },
  {
    "row_id": "row3",
    "question": "get number of schedules of type inspection month wise for year 2025"
  }
]
```

## Files Modified

1. **app/services/sql_generator.py**
   - Enhanced `parse_multi_questions()` method with better pattern matching
   - Added reverse ordinal support
   - Improved text cleanup logic

2. **MULTI_QUESTION_USAGE.md**
   - Documented new supported patterns
   - Added examples with reverse ordinals and natural language variations

## Testing

Two test scripts created:

1. **test_parser_debug.py** - Quick debugging script for single questions
2. **test_parser_comprehensive.py** - Full test suite with 8 comprehensive test cases

Run tests with:
```bash
python test_parser_comprehensive.py
```

## Impact

These improvements make the parser more robust and user-friendly, allowing for more natural language input without requiring users to follow strict formatting rules. Users can now phrase their multi-question requests in whatever way feels natural to them.
