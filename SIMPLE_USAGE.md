# Simple Usage Guide

## The Simplest Possible Request

Just send your question:

```json
{
  "question": "Show all active users"
}
```

That's it! Everything else is handled automatically.

## What Happens Automatically?

1. **Schema loaded from local file** (fast, no DB connection)
2. **Similar queries searched** (from FAISS vector DB)
3. **Question + context sent to OpenAI** (only the question is new)
4. **SQL generated and returned**

## API Examples

### Python (Minimal)

```python
import requests

response = requests.post(
    "http://localhost:8000/api/v1/generate-sql",
    json={"question": "Show all active users"}
)

print(response.json()['sql_query'])
```

### cURL (Minimal)

```bash
curl -X POST "http://localhost:8000/api/v1/generate-sql" \
  -H "Content-Type: application/json" \
  -d '{"question": "Show all active users"}'
```

### JavaScript/Node.js

```javascript
const response = await fetch('http://localhost:8000/api/v1/generate-sql', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    question: "Show all active users"
  })
});

const data = await response.json();
console.log(data.sql_query);
```

## Optional Parameters (Advanced)

All parameters have smart defaults. Only override if needed:

```json
{
  "question": "Show all active users",
  "database_url": "mysql://...",           // Optional: defaults to config
  "use_context": true,                      // Optional: default true
  "max_context_results": 3,                 // Optional: default 3
  "schema_file": "./schemas/my_schema.json" // Optional: uses default file
}
```

## Common Use Cases

### 1. Basic Query (99% of use cases)

```python
# Just the question
response = requests.post(url, json={
    "question": "Count all orders from last month"
})
```

### 2. Without Similar Queries

```python
# Disable semantic search if not needed
response = requests.post(url, json={
    "question": "Show all users",
    "use_context": False
})
```

### 3. Custom Schema File

```python
# Use different schema file
response = requests.post(url, json={
    "question": "Show all users",
    "schema_file": "./schemas/production_schema.json"
})
```

### 4. Force Database Connection

```python
# Skip schema file, connect to DB (slower)
response = requests.post(url, json={
    "question": "Show all users",
    "schema_file": ""  # Empty string = no file
})
```

## Response Format

```json
{
  "sql_query": "SELECT * FROM users WHERE status = 'active'",
  "question": "Show all active users",
  "similar_queries": [
    {
      "question": "List all users",
      "sql_query": "SELECT * FROM users",
      "similarity": 0.87
    }
  ],
  "execution_time": 0.234,
  "confidence": null
}
```

## Complete Workflow

### One-Time Setup

1. Export your schema (once):
   ```bash
   curl -X POST "http://localhost:8000/api/v1/schema/export" \
     -d '{"file_name": "database_schema"}'
   ```

2. Verify file created:
   ```bash
   ls schemas/database_schema.json
   ```

### Every Request After That

Just send questions:

```python
questions = [
    "Show all active users",
    "Count orders from last month",
    "Top 10 products by revenue"
]

for q in questions:
    response = requests.post(url, json={"question": q})
    print(response.json()['sql_query'])
```

## What Gets Sent to OpenAI?

**Request to your API:**
```json
{
  "question": "Show all active users"
}
```

**What your API sends to OpenAI:**
```
DATABASE SCHEMA:
Table: users
Columns:
  - id: INTEGER (PRIMARY KEY)
  - username: VARCHAR(255)
  - status: VARCHAR(50)
  ...

SIMILAR QUERIES FROM HISTORY:
Example 1:
Question: List all users
SQL: SELECT * FROM users

QUESTION:
Show all active users

Generate the SQL query for this question:
```

**OpenAI never sees:**
- Your database credentials
- Your database connection
- Your raw schema file
- Anything except the formatted prompt above

## Error Handling

```python
import requests

try:
    response = requests.post(url, json={"question": "Show users"})
    response.raise_for_status()

    sql = response.json()['sql_query']
    print(f"Generated SQL: {sql}")

except requests.exceptions.HTTPError as e:
    print(f"API Error: {e}")
    print(response.json().get('detail', 'Unknown error'))

except Exception as e:
    print(f"Error: {e}")
```

## Tips

1. **Keep questions clear**: Better questions = better SQL
   - Good: "Show active users registered in 2024"
   - Bad: "users stuff"

2. **Use natural language**: The AI understands context
   - "Show me" = SELECT
   - "Count" = SELECT COUNT(*)
   - "Top 10" = LIMIT 10

3. **Reference your tables**: Use actual table names
   - Good: "Show all users from the users table"
   - Better: "Show all active users" (if status column exists)

4. **Re-export schema after changes**: Database schema changed? Re-export:
   ```bash
   curl -X POST "http://localhost:8000/api/v1/schema/export"
   ```

## Summary

**Minimum request:**
```json
{"question": "Show all active users"}
```

**Everything else is automatic:**
- ✓ Schema from local file
- ✓ Similar queries from FAISS
- ✓ Only question sent to OpenAI
- ✓ Fast, private, secure

That's it!
