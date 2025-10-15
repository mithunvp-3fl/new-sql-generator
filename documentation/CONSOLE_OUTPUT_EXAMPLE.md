# Multi-Question Console Output Example

This document shows what you'll see in the console when the multi-question endpoint processes a request.

## Example Request

```json
{
  "questions": "first row show all products with name, price, status, second row count orders by month, third row get top 5 customers by revenue"
}
```

## Console Output

```
================================================================================
Multi-Question Request Summary
================================================================================
Total questions parsed: 3
Row identifiers: row1, row2, row3

Questions breakdown:
  1. [row1] show all products with name, price, status
  2. [row2] count orders by month
  3. [row3] get top 5 customers by revenue
================================================================================

[row1] LLM responded in 0.523s
[row1] Generated SQL: SELECT name, price, status FROM products LIMIT 100

[row2] LLM responded in 0.412s
[row2] Generated SQL: SELECT MONTH(FROM_UNIXTIME(order_date/1000)) as month, COUNT(*) as count FROM orders GRO...

[row3] LLM responded in 0.567s
[row3] Generated SQL: SELECT customer_name, SUM(revenue) as total_revenue FROM customers GROUP BY customer_na...

================================================================================
Multi-Question Processing Complete
================================================================================
Total questions: 3
Successfully executed: 3
Failed: 0
Total processing time: 2.145s

Results summary:
  ✓ row1: 15 rows returned (0.042s)
  ✓ row2: 12 rows returned (0.038s)
  ✓ row3: 5 rows returned (0.055s)
================================================================================
```

## With Errors

If some queries fail, you'll see:

```
================================================================================
Multi-Question Request Summary
================================================================================
Total questions parsed: 3
Row identifiers: row1, row2, row3

Questions breakdown:
  1. [row1] show all products
  2. [row2] count orders from invalid_table
  3. [row3] get customers
================================================================================

[row1] LLM responded in 0.523s
[row1] Generated SQL: SELECT * FROM products LIMIT 100

[row2] LLM responded in 0.412s
[row2] Generated SQL: SELECT COUNT(*) FROM invalid_table LIMIT 100

[row3] LLM responded in 0.567s
[row3] Generated SQL: SELECT * FROM customers LIMIT 100

================================================================================
Multi-Question Processing Complete
================================================================================
Total questions: 3
Successfully executed: 2
Failed: 1
Total processing time: 2.145s

Results summary:
  ✓ row1: 15 rows returned (0.042s)
  ✗ row2: 0 rows returned (0.015s)
  ✓ row3: 8 rows returned (0.055s)
================================================================================
```

## Information Displayed

### Initial Summary (After Parsing)
- **Total questions parsed**: Number of questions identified in the input
- **Row identifiers**: List of all row IDs (row1, row2, row3, etc.)
- **Questions breakdown**: Each question with its row ID and text (truncated to 80 chars)

### Per-Question (After LLM Response)
- **LLM response time**: How long it took the LLM to generate the SQL
- **Generated SQL**: The SQL query (truncated to 100 chars for readability)

### Final Summary (After All Processing)
- **Total questions**: Total number of questions processed
- **Successfully executed**: Count of queries that ran successfully
- **Failed**: Count of queries that failed
- **Total processing time**: Time for entire request
- **Results summary**: Per-row status with:
  - ✓ for success, ✗ for failure
  - Row ID
  - Number of rows returned
  - Execution time

## Benefits

1. **Progress tracking**: See each question being processed in real-time
2. **Performance monitoring**: Track LLM response time and SQL execution time
3. **Error visibility**: Immediately see which rows failed
4. **Debugging**: SQL queries are shown for verification
5. **Summary statistics**: Quick overview of success/failure rates
