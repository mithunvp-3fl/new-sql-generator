# Quick Start Guide

Get the Text-to-SQL Generator running in 5 minutes!

## Prerequisites

- Python 3.8 or higher
- OpenAI API key ([Get one here](https://platform.openai.com/api-keys))
- A database to query (PostgreSQL, MySQL, SQLite, etc.)

## Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

## Step 2: Configure Environment

Create a `.env` file in the project root:

```bash
cp .env.example .env
```

Edit `.env` and add your OpenAI API key:

```
OPENAI_API_KEY=sk-your-actual-api-key-here
DATABASE_URL=sqlite:///./sql_generator.db
CHROMA_PERSIST_DIRECTORY=./chroma_db
```

## Step 3: Start the Server

```bash
python -m app.main
```

You should see:
```
Starting up application...
Database initialized at: sqlite:///./sql_generator.db
ChromaDB directory: ./chroma_db
INFO:     Uvicorn running on http://0.0.0.0:8000
```

## Step 4: Test the API

Open your browser and go to:
- **API Documentation**: http://localhost:8000/docs
- **Interactive UI**: Try the endpoints in the Swagger UI

Or use curl:

```bash
# Health check
curl http://localhost:8000/api/v1/health

# Generate SQL
curl -X POST http://localhost:8000/api/v1/generate-sql \
  -H "Content-Type: application/json" \
  -d '{
    "question": "Show all users who registered in the last 7 days",
    "use_context": true
  }'
```

## Step 5: Run Examples

```bash
python example_usage.py
```

This will demonstrate all the API features.

## Common Commands

### Start server with auto-reload (development)
```bash
uvicorn app.main:app --reload
```

### Start server on custom port
```bash
uvicorn app.main:app --port 8080
```

### Start server accessible from other machines
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Using with Your Database

To use with your own database, provide the database URL in the request:

```python
import requests

response = requests.post(
    "http://localhost:8000/api/v1/generate-sql",
    json={
        "question": "Show top 10 customers by revenue",
        "database_url": "postgresql://user:pass@localhost:5432/mydb",
        "use_context": True
    }
)

print(response.json()["sql_query"])
```

## Supported Database URLs

- **PostgreSQL**: `postgresql://user:password@localhost:5432/dbname`
- **MySQL**: `mysql+pymysql://user:password@localhost:3306/dbname`
- **SQLite**: `sqlite:///./path/to/database.db`
- **SQL Server**: `mssql+pyodbc://user:password@localhost/dbname`

## Example Workflow

1. **First Query** (no context):
   ```bash
   curl -X POST http://localhost:8000/api/v1/generate-sql \
     -H "Content-Type: application/json" \
     -d '{"question": "Show all active users"}'
   ```

2. **Similar Query** (with context):
   ```bash
   curl -X POST http://localhost:8000/api/v1/generate-sql \
     -H "Content-Type: application/json" \
     -d '{"question": "Get active users from last month", "use_context": true}'
   ```

   The second query will use the first query as context!

3. **View History**:
   ```bash
   curl http://localhost:8000/api/v1/history
   ```

## Troubleshooting

### "Module not found" errors
```bash
pip install -r requirements.txt
```

### "OpenAI API key not found"
Check your `.env` file has:
```
OPENAI_API_KEY=sk-your-key-here
```

### Port already in use
```bash
uvicorn app.main:app --port 8001
```

### Database connection errors
Verify your database URL format and that the database is accessible.

## Next Steps

- Read the full [README.md](README.md) for detailed documentation
- Explore the API at http://localhost:8000/docs
- Check out [example_usage.py](example_usage.py) for more examples
- Customize prompts in `app/services/sql_generator.py`

## Need Help?

- Check the logs in the terminal where the server is running
- Visit http://localhost:8000/docs for API documentation
- Review error messages in the response JSON

Enjoy converting natural language to SQL!
