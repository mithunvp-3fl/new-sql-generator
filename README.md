# Context-Aware Text-to-SQL Generator

A powerful FastAPI-based application that converts natural language questions into SQL queries using OpenAI's GPT models, with semantic search capabilities for context-aware query generation.

## Features

- **Text-to-SQL Conversion**: Convert natural language questions to SQL queries using OpenAI GPT-4
- **Database Schema Analysis**: Automatically analyzes database schema to provide context
- **Semantic Search**: Uses ChromaDB and OpenAI embeddings to find similar historical queries
- **Context-Aware Generation**: Learns from previous queries to improve accuracy
- **Query History**: Stores all queries and responses for future reference
- **Multiple Database Support**: Works with PostgreSQL, MySQL, SQLite, and more
- **RESTful API**: Built with FastAPI for high performance
- **Automatic Documentation**: Interactive API docs via Swagger UI

## Architecture

```
app/
├── api/              # FastAPI routes and endpoints
├── core/             # Configuration and settings
├── models/           # SQLAlchemy database models
├── schemas/          # Pydantic schemas for validation
├── services/         # Business logic services
│   ├── sql_generator.py      # OpenAI SQL generation
│   └── semantic_search.py    # ChromaDB semantic search
└── utils/            # Utility functions
    └── schema_generator.py   # Database schema extraction
```

## Installation

1. Clone the repository:
```bash
cd new-sql-generator
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Create a `.env` file from the example:
```bash
cp .env.example .env
```

5. Edit `.env` and add your OpenAI API key:
```
OPENAI_API_KEY=your_actual_api_key_here
DATABASE_URL=sqlite:///./sql_generator.db
CHROMA_PERSIST_DIRECTORY=./chroma_db
```

## Usage

### Start the Server

```bash
python -m app.main
```

Or using uvicorn directly:
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:
- **API**: http://localhost:8000
- **Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### API Endpoints

#### 1. Generate SQL Query

**POST** `/api/v1/generate-sql`

Generate a SQL query from a natural language question.

Request:
```json
{
  "question": "Show me all users who registered in the last 30 days",
  "database_url": "postgresql://user:pass@localhost/mydb",
  "use_context": true,
  "max_context_results": 3
}
```

Response:
```json
{
  "sql_query": "SELECT * FROM users WHERE created_at >= NOW() - INTERVAL '30 days'",
  "question": "Show me all users who registered in the last 30 days",
  "similar_queries": [
    {
      "id": "1",
      "question": "Get users created in last week",
      "sql_query": "SELECT * FROM users WHERE created_at >= NOW() - INTERVAL '7 days'",
      "similarity": 0.85
    }
  ],
  "execution_time": 1.23,
  "confidence": null
}
```

#### 2. Get Database Schema

**POST** `/api/v1/schema`

Extract and view database schema.

Request:
```json
{
  "database_url": "postgresql://user:pass@localhost/mydb"
}
```

Response:
```json
{
  "schema_text": "Database Schema:\n\nTable: users\nColumns:\n  - id: INTEGER NOT NULL (PRIMARY KEY)\n  - name: VARCHAR(255) NOT NULL\n  - email: VARCHAR(255) NOT NULL\n  - created_at: TIMESTAMP NULL",
  "json_schema": "{ ... }"
}
```

#### 3. Find Similar Queries

**POST** `/api/v1/similar-queries`

Find similar queries using semantic search.

Request:
```json
{
  "question": "Show all active users",
  "limit": 5
}
```

Response:
```json
{
  "question": "Show all active users",
  "similar_queries": [
    {
      "id": "10",
      "question": "Get all active users",
      "sql_query": "SELECT * FROM users WHERE active = true",
      "similarity": 0.92
    }
  ],
  "count": 1
}
```

#### 4. Get Query History

**GET** `/api/v1/history?limit=10&offset=0`

Retrieve query history.

#### 5. Get Statistics

**GET** `/api/v1/stats`

Get system statistics.

Response:
```json
{
  "total_queries": 100,
  "successful_queries": 95,
  "failed_queries": 5,
  "indexed_queries": 95,
  "success_rate": 0.95
}
```

#### 6. Health Check

**GET** `/api/v1/health`

Check API health status.

## Python SDK Usage

```python
import requests

# Base URL
BASE_URL = "http://localhost:8000/api/v1"

# Generate SQL query
response = requests.post(
    f"{BASE_URL}/generate-sql",
    json={
        "question": "Find all orders from last month with total > 1000",
        "database_url": "postgresql://user:pass@localhost/mydb",
        "use_context": True
    }
)

result = response.json()
print(f"SQL Query: {result['sql_query']}")
print(f"Similar queries found: {len(result['similar_queries'])}")
```

## How It Works

1. **Schema Analysis**: The system analyzes your database schema to understand table structures, relationships, and constraints.

2. **Semantic Search**: When a question is received, it's converted to an embedding and compared against historical queries to find similar ones.

3. **Context Building**: The schema information and similar queries are combined to create rich context for the LLM.

4. **SQL Generation**: OpenAI's GPT model generates the SQL query based on:
   - Your natural language question
   - Database schema
   - Similar historical queries (if available)

5. **Storage & Indexing**: The generated query is stored in the database and indexed in ChromaDB for future semantic searches.

## Configuration

Edit `app/core/config.py` or use environment variables:

```python
OPENAI_API_KEY=your_key              # Required
DATABASE_URL=sqlite:///./sql.db      # Storage database
CHROMA_PERSIST_DIRECTORY=./chroma_db # ChromaDB storage
OPENAI_MODEL=gpt-4-turbo-preview    # Model to use
OPENAI_EMBEDDING_MODEL=text-embedding-3-small  # Embedding model
```

## Database Support

The application supports any database that SQLAlchemy supports:

- PostgreSQL: `postgresql://user:pass@localhost/dbname`
- MySQL: `mysql+pymysql://user:pass@localhost/dbname`
- SQLite: `sqlite:///./database.db`
- Microsoft SQL Server: `mssql+pyodbc://user:pass@localhost/dbname`

## Advanced Features

### Custom Prompts

Modify the system prompt in `app/services/sql_generator.py` to customize behavior:

```python
system_content = """You are an expert SQL query generator...
Add your custom instructions here...
"""
```

### Batch Processing

Process multiple questions:

```python
questions = [
    "Show all users",
    "Count total orders",
    "Find top 10 products"
]

for question in questions:
    response = requests.post(f"{BASE_URL}/generate-sql", json={"question": question})
    print(response.json()["sql_query"])
```

### Error Handling

Failed queries are stored with error messages for debugging:

```python
# Check failed queries
response = requests.get(f"{BASE_URL}/history")
queries = response.json()

failed = [q for q in queries if q["success"] == 0]
for q in failed:
    print(f"Question: {q['question']}")
    print(f"Error: {q['error_message']}")
```

## Best Practices

1. **Specific Questions**: Be specific in your questions for better results
   - Good: "Show users registered in January 2024 with email verified"
   - Bad: "Show some users"

2. **Schema Quality**: Ensure your database has descriptive table and column names

3. **Build Context**: The more queries you generate, the better the semantic search becomes

4. **Review Queries**: Always review generated SQL before executing on production databases

5. **Use Context**: Enable `use_context` to leverage historical queries

## Troubleshooting

### OpenAI API Errors
- Verify your API key is correct in `.env`
- Check your OpenAI account has credits
- Ensure you have access to GPT-4 (or change to gpt-3.5-turbo)

### Database Connection Errors
- Verify database URL format
- Check database is running and accessible
- Ensure user has proper permissions

### ChromaDB Issues
- Delete `chroma_db` directory and restart to reset
- Check disk space for storage

## Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## License

MIT License

## Support

For issues and questions:
- Open an issue on GitHub
- Check the API documentation at `/docs`

## Roadmap

- [ ] Query validation and safety checks
- [ ] Multi-database query execution
- [ ] Query optimization suggestions
- [ ] Support for more complex queries (subqueries, CTEs)
- [ ] User authentication and API keys
- [ ] Rate limiting
- [ ] Caching layer
- [ ] Query explanation feature
- [ ] Support for NoSQL databases
