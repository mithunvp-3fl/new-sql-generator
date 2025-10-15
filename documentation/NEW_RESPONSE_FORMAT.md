# New Multi-Question Response Format

## Overview

The multi-question endpoint now returns a cleaner, more organized structure where:
- **`metadata`** contains arrays of data for each row (row1, row2, etc.)
- **`sql_queries`** contains the SQL query for each row
- **`execution_details`** contains execution metadata, vega specs, errors, etc.

## Response Structure

```json
{
  "metadata": {
    "row1": [
      {"col1": "val1", "col2": "val2"},
      {"col1": "val3", "col2": "val4"}
    ],
    "row2": [
      {"count": 42}
    ],
    "row3": [...]
  },
  "sql_queries": {
    "row1": "SELECT col1, col2 FROM table WHERE...",
    "row2": "SELECT COUNT(*) as count FROM...",
    "row3": "SELECT..."
  },
  "execution_details": {
    "row1": {
      "generation_time": 0.523,
      "execution_success": true,
      "row_count": 2,
      "execution_time": 0.042,
      "columns": ["col1", "col2"],
      "vega_lite_spec": {...},
      "error": null
    },
    "row2": {...},
    "row3": {...}
  },
  "total_time": 2.5,
  "success_count": 3,
  "error_count": 0
}
```

## Key Changes

### Before (Old Format)
```json
{
  "metadata": {
    "row1": {
      "data": [{...}, {...}],
      "sql_query": "SELECT...",
      "execution_success": true,
      ...
    }
  }
}
```

### After (New Format)
```json
{
  "metadata": {
    "row1": [{...}, {...}]  // Just the array
  },
  "sql_queries": {
    "row1": "SELECT..."  // SQL in separate section
  },
  "execution_details": {
    "row1": {  // All other details here
      "execution_success": true,
      ...
    }
  }
}
```

## Benefits

✅ **Cleaner metadata** - Just arrays, matching the expected format
✅ **Organized structure** - SQL queries and details in separate sections
✅ **Easy access** - `result['metadata']['row1']` gives you the array directly
✅ **Better separation** - Data, queries, and execution info clearly separated
✅ **Consistent format** - metadata is always `{row_id: array}` format

## Usage Examples

### Python

```python
import requests

response = requests.post("http://localhost:8000/multi-question", json={
    "questions": "first row show users, second row count orders, third row get products"
})

result = response.json()

# Access data directly from metadata
row1_data = result['metadata']['row1']  # Array of results
print(f"Row 1 has {len(row1_data)} records")

# Get SQL query
row1_sql = result['sql_queries']['row1']
print(f"SQL: {row1_sql}")

# Get execution details
row1_details = result['execution_details']['row1']
print(f"Execution time: {row1_details['execution_time']}s")
print(f"Success: {row1_details['execution_success']}")

# Access vega spec
if row1_details.get('vega_lite_spec'):
    vega_spec = row1_details['vega_lite_spec']
    # Render chart...

# Iterate through all results
for row_id, data_array in result['metadata'].items():
    sql = result['sql_queries'][row_id]
    details = result['execution_details'][row_id]

    print(f"\n{row_id}:")
    print(f"  Rows: {len(data_array)}")
    print(f"  SQL: {sql[:50]}...")
    print(f"  Time: {details['execution_time']}s")
```

### JavaScript

```javascript
fetch('http://localhost:8000/multi-question', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({
    questions: 'first row show sales, second row count orders'
  })
})
.then(response => response.json())
.then(result => {
  // Access data arrays
  const row1Data = result.metadata.row1;  // Array
  const row2Data = result.metadata.row2;  // Array

  // Get SQL queries
  const row1SQL = result.sql_queries.row1;
  const row2SQL = result.sql_queries.row2;

  // Get execution details
  const row1Details = result.execution_details.row1;
  const row2Details = result.execution_details.row2;

  // Render charts if available
  if (row1Details.vega_lite_spec) {
    vegaEmbed('#chart1', row1Details.vega_lite_spec);
  }
});
```

## Complete Example Response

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
      {"month": "January", "total": 45},
      {"month": "February", "total": 52}
    ]
  },
  "sql_queries": {
    "row1": "SELECT schedule_id, name, status FROM schedule WHERE status = 'active' LIMIT 100",
    "row2": "SELECT status, COUNT(*) as count FROM defects GROUP BY status LIMIT 100",
    "row3": "SELECT MONTHNAME(FROM_UNIXTIME(audit_date/1000)) as month, COUNT(*) as total FROM schedule WHERE YEAR(FROM_UNIXTIME(audit_date/1000)) = 2025 GROUP BY MONTH(FROM_UNIXTIME(audit_date/1000)) LIMIT 100"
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
        "title": "show active schedules",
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
      "vega_lite_spec": {...},
      "error": null
    },
    "row3": {
      "generation_time": 0.567,
      "execution_success": true,
      "row_count": 2,
      "execution_time": 0.055,
      "columns": ["month", "total"],
      "vega_lite_spec": {...},
      "error": null
    }
  },
  "total_time": 2.145,
  "success_count": 3,
  "error_count": 0
}
```

## Error Handling

When a query fails, the metadata still contains an empty array:

```json
{
  "metadata": {
    "row1": [{...}],  // Success
    "row2": [],       // Failed - empty array
    "row3": [{...}]   // Success
  },
  "sql_queries": {
    "row1": "SELECT...",
    "row2": "SELECT * FROM invalid_table",
    "row3": "SELECT..."
  },
  "execution_details": {
    "row2": {
      "execution_success": false,
      "error": "Table 'invalid_table' doesn't exist",
      "row_count": 0,
      ...
    }
  }
}
```

## Migration Guide

If you were using the old format:

### Old Code
```python
data = result['metadata']['row1']['data']
sql = result['metadata']['row1']['sql_query']
success = result['metadata']['row1']['execution_success']
```

### New Code
```python
data = result['metadata']['row1']  # Direct array access
sql = result['sql_queries']['row1']
success = result['execution_details']['row1']['execution_success']
```

## Summary

The new format provides:
- **Direct array access** via `metadata[row_id]`
- **Clear separation** of data, queries, and execution details
- **Cleaner structure** that matches expectations
- **Same functionality** - all information still available
- **Better organization** - easier to navigate and use

This makes the API response more intuitive and aligned with the requirement that "metadata row1, row2 should be an array"! 🎯
