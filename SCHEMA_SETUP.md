# Schema File Setup Guide

## Overview

To optimize performance and reduce database load, this application can use a **local schema file** instead of connecting to the database for every query. This means:

- **Only the question** is sent to OpenAI API
- **Schema and similar queries** are loaded locally
- **Faster query generation** (no database connection overhead)
- **Works offline** (after initial schema export)

## Quick Setup (3 Steps)

### Step 1: Export Your Database Schema

Use the API endpoint to export your schema once:

```bash
curl -X POST "http://localhost:8000/api/v1/schema/export" \
  -H "Content-Type: application/json" \
  -d '{
    "file_name": "database_schema"
  }'
```

Or use Python:

```python
import requests

response = requests.post(
    "http://localhost:8000/api/v1/schema/export",
    json={"file_name": "database_schema"}
)

print(response.json())
# Output: {"file_path": "D:\\...\\schemas\\database_schema.json", ...}
```

This will create `schemas/database_schema.json` in your project directory.

### Step 2: Verify the Schema File

Check that the file was created:

```bash
ls -la schemas/
# Should show: database_schema.json
```

The file path should match the `DEFAULT_SCHEMA_FILE` in your `.env`:

```env
DEFAULT_SCHEMA_FILE=./schemas/database_schema.json
USE_SCHEMA_FILE_BY_DEFAULT=true
```

### Step 3: Use the API

Now when you call `/generate-sql`, it will automatically use the schema file:

```python
import requests

response = requests.post(
    "http://localhost:8000/api/v1/generate-sql",
    json={
        "question": "Show all active users"
        # No need to specify schema_file - it uses the default automatically
    }
)

print(response.json()['sql_query'])
```

## How It Works

### What Gets Sent to OpenAI?

**Only this:**
```
QUESTION: Show all active users

DATABASE SCHEMA:
Table: users
Columns:
  - id: INTEGER NOT NULL (PRIMARY KEY)
  - name: VARCHAR(255) NOT NULL
  - status: VARCHAR(50) NOT NULL
  ...

SIMILAR QUERIES FROM HISTORY:
Example 1:
Question: List all users
SQL: SELECT * FROM users
...

Generate the SQL query for this question:
```

### What Stays Local?

- Database schema (loaded from `schemas/database_schema.json`)
- Similar queries (loaded from FAISS vector database)
- Database credentials (never sent anywhere)

## Configuration Options

### Use Schema File by Default (Recommended)

```env
USE_SCHEMA_FILE_BY_DEFAULT=true
DEFAULT_SCHEMA_FILE=./schemas/database_schema.json
```

With this setting, all requests automatically use the schema file.

### Disable Schema File (Connect to DB Each Time)

```env
USE_SCHEMA_FILE_BY_DEFAULT=false
```

Or specify in the request:

```python
response = requests.post(
    "http://localhost:8000/api/v1/generate-sql",
    json={
        "question": "Show all users",
        "schema_file": None  # Force database connection
    }
)
```

### Use Different Schema File Per Request

```python
response = requests.post(
    "http://localhost:8000/api/v1/generate-sql",
    json={
        "question": "Show all users",
        "schema_file": "./schemas/production_schema.json"
    }
)
```

## Updating Your Schema

When your database schema changes (new tables, columns, etc.), re-export:

```bash
curl -X POST "http://localhost:8000/api/v1/schema/export" \
  -H "Content-Type: application/json" \
  -d '{"file_name": "database_schema"}'
```

The old file will be overwritten.

## Export Specific Tables Only

To reduce file size or focus on specific tables:

```python
response = requests.post(
    "http://localhost:8000/api/v1/schema/export",
    json={
        "tables": ["users", "orders", "products"],
        "file_name": "core_tables_schema"
    }
)
```

Then use it:

```python
response = requests.post(
    "http://localhost:8000/api/v1/generate-sql",
    json={
        "question": "Show recent orders",
        "schema_file": "./schemas/core_tables_schema.json"
    }
)
```

## Benefits

1. **Faster**: No database connection overhead (~50-200ms saved per query)
2. **Cheaper**: Fewer database connections = lower resource usage
3. **Secure**: Database credentials never leave your server
4. **Privacy**: Only questions sent to OpenAI, not schema details
5. **Offline**: Works without database access (after export)
6. **Versioning**: Schema files can be version controlled
7. **Documentation**: Schema file serves as database documentation

## Troubleshooting

### Schema file not found

**Error**: `Default schema file not found: ./schemas/database_schema.json`

**Solution**: Export your schema first (Step 1 above)

### Old schema being used

**Problem**: New tables/columns not appearing in generated SQL

**Solution**: Re-export your schema to update the file

### Want to disable schema file

**Solution**: Set in `.env`:
```env
USE_SCHEMA_FILE_BY_DEFAULT=false
```

## Advanced Usage

### Multiple Environments

```bash
# Export production schema
curl -X POST "http://localhost:8000/api/v1/schema/export" \
  -H "Content-Type: application/json" \
  -d '{"file_name": "prod_schema"}'

# Export staging schema
curl -X POST "http://localhost:8000/api/v1/schema/export" \
  -H "Content-Type: application/json" \
  -d '{"database_url": "mysql://user:pass@staging/db", "file_name": "staging_schema"}'
```

### Automation

Add to your deployment/CI pipeline:

```bash
# After schema migrations, update the schema file
python -c "
import requests
resp = requests.post('http://localhost:8000/api/v1/schema/export',
                     json={'file_name': 'database_schema'})
print(f'Schema updated: {resp.json()}')
"
```

## Summary

1. **Export once**: `POST /api/v1/schema/export`
2. **File created**: `schemas/database_schema.json`
3. **Use everywhere**: Automatically used for all SQL generation
4. **Update when needed**: Re-export after schema changes

Only your **questions** go to OpenAI. Everything else stays local.
