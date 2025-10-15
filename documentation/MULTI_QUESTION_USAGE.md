# Multi-Question Endpoint Usage Guide

## Overview

The `/multi-question` endpoint allows you to process multiple natural language questions in a single API request. Row identifiers are embedded naturally within the question text (like "first row", "second row", "1st row", "2nd row"), and the results are returned grouped by these row identifiers.

**Key Feature**: Questions can contain commas and normal punctuation - the parser intelligently identifies row markers to split questions.

## Endpoint

```
POST /multi-question
```

## Input Format

### Format 1: Natural Language with Embedded Row Numbers (Recommended)

Row identifiers are part of the question text itself. Questions can contain commas!

**Supported row identifier formats:**
- Word form: `first row`, `second row`, `third row`, etc.
- Numeric form: `1st row`, `2nd row`, `3rd row`, etc.
- Simple form: `row 1`, `row 2`, `row 3` or `row1`, `row2`, `row3`
- Reverse ordinal: `row 3rd`, `row 2nd`, `row 1st` (also supported!)
- Natural phrases: `on the first row`, `the 2nd row`, `and the row 3rd`

The parser intelligently handles:
- Leading phrases like "on the", "and the", "or the"
- Trailing phrases like "should have", "should be", "will have"
- Connecting words between questions like ", and the", ", or the"

```json
{
  "questions": "first row show all active users with name, email, and status, second row count total orders by month, year, third row get top 10 products by revenue, price"
}
```

```json
{
  "questions": "1st row list products with price > 100, category = electronics, 2nd row sum revenue by customer, region, 3rd row show defects by status, priority"
}
```

```json
{
  "questions": "generate on the first row top 5 defects for schedules in last month, the 2nd row should have counts by type, and the row 3rd get monthly summary for 2025"
}
```

### Format 2: List of Objects (Structured)

```json
{
  "questions": [
    {"row_id": "row1", "question": "Show all active users"},
    {"row_id": "row2", "question": "Count total orders"},
    {"row_id": "row3", "question": "Get top 10 products by revenue"}
  ]
}
```

## Optional Parameters

```json
{
  "questions": "first row question1, second row question2",
  "database_url": "mysql+mysqlconnector://user:pass@host:port/db",  // Optional: override default DB
  "schema_file": "./schemas/my_schema.json",                         // Optional: use specific schema file
  "use_context": true,                                               // Optional: enable semantic search
  "limit": 100                                                       // Optional: max rows per query (1-1000)
}
```

## Output Format

The response is organized into three main sections for better clarity:

### 1. `metadata` - Data arrays for each row

```json
{
  "metadata": {
    "row1": [
      {"id": 1, "name": "John", "status": "active"},
      {"id": 2, "name": "Jane", "status": "active"}
    ],
    "row2": [
      {"total_orders": 1523}
    ]
  }
}
```

### 2. `sql_queries` - Generated SQL for each row

```json
{
  "sql_queries": {
    "row1": "SELECT id, name, status FROM users WHERE status = 'active' LIMIT 100",
    "row2": "SELECT COUNT(*) as total_orders FROM orders LIMIT 100"
  }
}
```

### 3. `execution_details` - Execution metadata for each row

```json
{
  "execution_details": {
    "row1": {
      "generation_time": 0.523,
      "execution_success": true,
      "row_count": 2,
      "execution_time": 0.042,
      "columns": ["id", "name", "status"],
      "vega_lite_spec": {
        "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
        "mark": "bar",
        "data": {"values": [{"id": 1, "name": "John", "status": "active"}]},
        "encoding": {
          "x": {"field": "name", "type": "nominal"},
          "y": {"field": "id", "type": "quantitative"}
        },
        "title": "show all active users",
        "width": "container",
        "height": 400
      },
      "error": null
    },
    "row2": {
      "generation_time": 0.412,
      "execution_success": true,
      "row_count": 1,
      "execution_time": 0.028,
      "columns": ["total_orders"],
      "vega_lite_spec": null,
      "error": null
    }
  }
}
```

### 4. Summary Statistics

```json
{
  "total_time": 2.145,
  "success_count": 2,
  "error_count": 0
}
```

## Complete Example

### Request

```bash
curl -X POST "http://localhost:8000/multi-question" \
  -H "Content-Type: application/json" \
  -d '{
    "questions": "first row show active schedules with id, name, status, second row count defects by status, priority, third row get monthly summary for 2025"
  }'
```

### Response

```json
{
  "metadata": {
    "row1": [
      {"schedule_id": 1, "name": "Production Line A", "status": "active"},
      {"schedule_id": 2, "name": "Production Line B", "status": "active"}
    ],
    "row2": [
      {"status": "open", "count": 42},
      {"status": "closed", "count": 158}
    ],
    "row3": [
      {"month": "January", "total_audits": 45},
      {"month": "February", "total_audits": 52}
    ]
  },
  "sql_queries": {
    "row1": "SELECT schedule_id, name, status FROM schedule WHERE status = 'active' LIMIT 100",
    "row2": "SELECT status, COUNT(*) as count FROM defects GROUP BY status LIMIT 100",
    "row3": "SELECT MONTHNAME(FROM_UNIXTIME(audit_date/1000)) as month, COUNT(*) as total_audits FROM schedule WHERE YEAR(FROM_UNIXTIME(audit_date/1000)) = 2025 GROUP BY MONTH(FROM_UNIXTIME(audit_date/1000)) LIMIT 100"
  },
  "execution_details": {
    "row1": {
      "generation_time": 0.523,
      "execution_success": true,
      "row_count": 2,
      "execution_time": 0.042,
      "columns": ["schedule_id", "name", "status"],
      "vega_lite_spec": {
        "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
        "mark": "bar",
        "data": {"values": [...]},
        "encoding": {...},
        "title": "show active schedules with id, name, status",
        "width": "container",
        "height": 400
      },
      "error": null
    },
    "row2": {
      "generation_time": 0.489,
      "execution_success": true,
      "row_count": 2,
      "execution_time": 0.038,
      "columns": ["status", "count"],
      "vega_lite_spec": {
        "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
        "mark": "bar",
        "data": {"values": [...]},
        "encoding": {...},
        "title": "count defects by status, priority",
        "width": "container",
        "height": 400
      },
      "error": null
    },
    "row3": {
      "generation_time": 0.567,
      "execution_success": true,
      "row_count": 2,
      "execution_time": 0.055,
      "columns": ["month", "total_audits"],
      "vega_lite_spec": {
        "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
        "mark": "bar",
        "data": {"values": [...]},
        "encoding": {...},
        "title": "get monthly audit summary for 2025",
        "width": "container",
        "height": 400
      },
      "error": null
    }
  },
  "total_time": 2.145,
  "success_count": 3,
  "error_count": 0
}
```

## Error Handling

If an individual question fails, the endpoint continues processing other questions:

```json
{
  "metadata": {
    "row1": [{"id": 1, "name": "John"}],
    "row2": [],
    "row3": [{"total": 100}]
  },
  "sql_queries": {
    "row1": "SELECT * FROM users LIMIT 100",
    "row2": "SELECT * FROM invalid_table",
    "row3": "SELECT COUNT(*) as total FROM orders"
  },
  "execution_details": {
    "row1": {
      "generation_time": 0.345,
      "execution_success": true,
      "row_count": 1,
      "execution_time": 0.021,
      "columns": ["id", "name"],
      "vega_lite_spec": {...},
      "error": null
    },
    "row2": {
      "generation_time": 0.234,
      "execution_success": false,
      "row_count": 0,
      "execution_time": 0.015,
      "columns": [],
      "vega_lite_spec": null,
      "error": "Table 'invalid_table' doesn't exist"
    },
    "row3": {
      "generation_time": 0.298,
      "execution_success": true,
      "row_count": 1,
      "execution_time": 0.018,
      "columns": ["total"],
      "vega_lite_spec": null,
      "error": null
    }
  },
  "total_time": 1.234,
  "success_count": 2,
  "error_count": 1
}
```

## Python Usage Example

```python
import requests

# Prepare multiple questions with embedded row numbers
# Note: Questions can contain commas naturally!
payload = {
    "questions": "first row show all active users with name, email, status, second row count orders by month, year, third row get top products by revenue, price"
}

# Make API request
response = requests.post("http://localhost:8000/multi-question", json=payload)

# Parse response
if response.status_code == 200:
    result = response.json()

    # Access data directly from metadata
    row1_data = result['metadata']['row1']
    print(f"Row 1 returned {len(row1_data)} records")

    # Check SQL query used
    row1_sql = result['sql_queries']['row1']
    print(f"SQL used: {row1_sql}")

    # Check execution details
    row1_details = result['execution_details']['row1']
    print(f"Execution time: {row1_details['execution_time']}s")
    print(f"Success: {row1_details['execution_success']}")

    # Check for errors
    if result['error_count'] > 0:
        for row_id in result['metadata'].keys():
            details = result['execution_details'][row_id]
            if details.get('error'):
                print(f"Error in {row_id}: {details['error']}")
```

## Use Cases

1. **Dashboard Data Loading**: Fetch data for multiple dashboard widgets in one request
2. **Report Generation**: Get all sections of a report simultaneously
3. **Batch Analysis**: Run multiple analytical queries at once
4. **Data Validation**: Check multiple data conditions in parallel

## Vega-Lite Visualizations

Each row's metadata includes a `vega_lite_spec` field containing a ready-to-render Vega-Lite visualization specification.

### Features:
- **Automatic Generation**: LLM generates appropriate visualizations based on the query
- **Data Embedded**: Actual query results are embedded in the spec
- **Ready to Render**: Can be directly passed to Vega-Lite renderer
- **Smart Defaults**: Chart type, encodings, and title automatically determined
- **Null for Simple Queries**: Single-value queries (like COUNT without GROUP BY) return null

### Using Vega-Lite Specs:

```python
import requests
import json

# Make request
response = requests.post("http://localhost:8000/multi-question", json={
    "questions": "first row show orders by month, second row count total revenue"
})

result = response.json()

# Get vega spec from execution details
vega_spec = result['execution_details']['row1']['vega_lite_spec']

if vega_spec:
    # Save to file or render in browser
    with open('chart.json', 'w') as f:
        json.dump(vega_spec, f)

    # Or render using vega-embed in HTML/JavaScript
    # Or use altair in Python: alt.Chart.from_dict(vega_spec)
```

## Benefits

- **Single API Call**: Reduce network overhead by processing multiple questions together
- **Organized Response**: Results grouped by row ID for easy consumption
- **Fault Tolerant**: Individual query failures don't stop processing of other questions
- **Detailed Metadata**: Get execution stats for each query
- **Flexible Input**: Support for both string and structured formats
- **Built-in Visualizations**: Vega-Lite specs included for each query

## Testing

Run the test script to see the endpoint in action:

```bash
python test_multi_question.py
```

Make sure your API server is running:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
