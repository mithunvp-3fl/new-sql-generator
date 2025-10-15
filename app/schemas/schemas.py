from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class SQLQueryRequest(BaseModel):
    """Request schema for SQL query generation

    Minimal usage - just send a question:
    {
        "question": "Show all active users"
    }

    All other fields are optional and have smart defaults.
    """

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "question": "Show all active users"
                },
                {
                    "question": "Count orders from last month"
                },
                {
                    "question": "Get top 10 products by revenue"
                }
            ]
        }
    }

    question: str = Field(
        ...,
        description="Natural language question to convert to SQL"
    )
    database_url: Optional[str] = Field(
        default=None,
        description="[Advanced] Database connection URL (uses configured default if not provided)",
        exclude=True
    )
    use_context: bool = Field(
        default=True,
        description="[Advanced] Use semantic search for similar queries",
        exclude=True
    )
    max_context_results: int = Field(
        default=3,
        description="[Advanced] Maximum number of similar queries to include",
        ge=0,
        le=10,
        exclude=True
    )
    schema_file: Optional[str] = Field(
        default=None,
        description="[Advanced] Path to custom schema file",
        exclude=True
    )
    limit: int = Field(
        default=100,
        description="[Advanced] Maximum number of rows to return",
        ge=1,
        le=1000,
        exclude=True
    )


class SQLQueryResponse(BaseModel):
    """Response schema for SQL query generation and execution"""

    # SQL Generation
    sql_query: str = Field(..., description="Generated SQL query")
    question: str = Field(..., description="Original question")
    generation_time: float = Field(..., description="Time taken to generate SQL")
    similar_queries: Optional[List[dict]] = Field(None, description="Similar queries from history")

    # SQL Execution Results
    execution_success: bool = Field(..., description="Whether query executed successfully")
    data: List[Dict[str, Any]] = Field(..., description="Query results as list of row dictionaries")
    columns: List[str] = Field(..., description="Column names in the result set")
    row_count: int = Field(..., description="Number of rows returned")
    sql_execution_time: float = Field(..., description="Query execution time in seconds")
    execution_error: Optional[str] = Field(None, description="Error message if execution failed")

    # Visualization
    vega_lite_spec: Optional[Dict[str, Any]] = Field(None, description="Vega-Lite visualization specification")

    # Total
    total_time: float = Field(..., description="Total time (generation + execution)")


class SQLQueryHistory(BaseModel):
    """Schema for SQL query history"""

    id: int
    question: str
    sql_query: str
    created_at: datetime
    success: int
    error_message: Optional[str] = None

    class Config:
        from_attributes = True


class SchemaRequest(BaseModel):
    """Request schema for database schema extraction"""

    database_url: Optional[str] = Field(None, description="Database connection URL (defaults to configured MySQL database)")
    tables: Optional[List[str]] = Field(None, description="List of specific tables to extract schema for (if None, extracts all tables)")


class SchemaResponse(BaseModel):
    """Response schema for database schema"""

    schema_text: str = Field(..., description="Formatted schema text")
    json_schema: str = Field(..., description="Schema as JSON")


class SimilarQueryRequest(BaseModel):
    """Request schema for finding similar queries"""

    question: str = Field(..., description="Question to find similar queries for")
    limit: int = Field(5, description="Maximum number of results")


class HealthResponse(BaseModel):
    """Health check response"""

    status: str
    version: str
    timestamp: datetime


class SchemaExportRequest(BaseModel):
    """Request schema for exporting database schema to file"""

    database_url: Optional[str] = Field(None, description="Database connection URL (defaults to configured database)")
    tables: Optional[List[str]] = Field(None, description="List of specific tables to export (if None, exports all tables)")
    file_name: Optional[str] = Field(None, description="Custom file name for the schema (defaults to generated name)")


class SchemaExportResponse(BaseModel):
    """Response schema for schema export"""

    message: str = Field(..., description="Success message")
    file_path: str = Field(..., description="Absolute path to the saved schema file")
    total_tables: int = Field(..., description="Number of tables exported")
    exported_at: str = Field(..., description="ISO timestamp of export")


class ExecuteSQLRequest(BaseModel):
    """Request schema for executing SQL queries"""

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "sql_query": "SELECT * FROM users LIMIT 10"
                }
            ]
        }
    }

    sql_query: str = Field(
        ...,
        description="SQL query to execute (SELECT queries only for safety)"
    )
    database_url: Optional[str] = Field(
        default=None,
        description="Optional: Database connection URL (uses configured default if not provided)"
    )
    limit: int = Field(
        default=100,
        description="Optional: Maximum number of rows to return (default: 100)",
        ge=1,
        le=1000
    )


class ExecuteSQLResponse(BaseModel):
    """Response schema for SQL execution"""

    success: bool = Field(..., description="Whether query executed successfully")
    data: List[Dict[str, Any]] = Field(..., description="Query results as list of row dictionaries")
    columns: List[str] = Field(..., description="Column names in the result set")
    row_count: int = Field(..., description="Number of rows returned")
    execution_time: float = Field(..., description="Query execution time in seconds")
    error: Optional[str] = Field(None, description="Error message if query failed")
    sql_query: str = Field(..., description="The SQL query that was executed")


class GenerateAndExecuteRequest(BaseModel):
    """Request schema for generating and executing SQL in one call"""

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "question": "Show all active users"
                }
            ]
        }
    }

    question: str = Field(
        ...,
        description="Natural language question to convert to SQL and execute"
    )
    database_url: Optional[str] = Field(
        default=None,
        description="Optional: Database connection URL"
    )
    schema_file: Optional[str] = Field(
        default=None,
        description="Optional: Path to schema file"
    )
    use_context: bool = Field(
        default=True,
        description="Optional: Use semantic search for similar queries"
    )
    limit: int = Field(
        default=100,
        description="Optional: Maximum number of rows to return",
        ge=1,
        le=1000
    )


class GenerateAndExecuteResponse(BaseModel):
    """Response schema for generate and execute"""

    # SQL Generation
    sql_query: str = Field(..., description="Generated SQL query")
    question: str = Field(..., description="Original question")
    generation_time: float = Field(..., description="Time taken to generate SQL")

    # SQL Execution
    execution_success: bool = Field(..., description="Whether query executed successfully")
    data: List[Dict[str, Any]] = Field(..., description="Query results")
    columns: List[str] = Field(..., description="Column names")
    row_count: int = Field(..., description="Number of rows returned")
    execution_time: float = Field(..., description="Query execution time")
    execution_error: Optional[str] = Field(None, description="Error message if execution failed")

    # Visualization
    vega_lite_spec: Optional[Dict[str, Any]] = Field(None, description="Vega-Lite visualization specification")

    # Additional info
    similar_queries: Optional[List[dict]] = Field(None, description="Similar queries from history")
    total_time: float = Field(..., description="Total time (generation + execution)")


class MultiQuestionRequest(BaseModel):
    """Request schema for processing multiple questions with row identifiers

    Row identifiers are embedded within the questions as natural text.
    Questions can contain commas and normal punctuation.

    Supported row identifier formats:
    - "first row", "second row", "third row", etc.
    - "1st row", "2nd row", "3rd row", etc.
    - "row 1", "row 2", "row 3", etc.
    - "row1", "row2", "row3", etc.

    Example input formats:
    {
        "questions": "first row show me all active users, second row count orders from last month, third row get top 10 products by revenue, price, and category"
    }

    {
        "questions": "1st row list products with price > 100, status = active, 2nd row sum revenue"
    }

    Or as structured list:
    {
        "questions": [
            {"row_id": "row1", "question": "Show all active users"},
            {"row_id": "row2", "question": "Count orders from last month"}
        ]
    }
    """

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "questions": "first row show all active users, second row count orders from last month, third row get top 10 products"
                },
                {
                    "questions": "1st row list products with price > 100, status = active, 2nd row sum revenue by month, year"
                },
                {
                    "questions": [
                        {"row_id": "row1", "question": "Show all active users"},
                        {"row_id": "row2", "question": "Count orders from last month"}
                    ]
                }
            ]
        }
    }

    questions: str | List[Dict[str, str]] = Field(
        ...,
        description="Questions with embedded row identifiers (e.g., 'first row question1, second row question2') or list of {row_id, question} objects. Questions can contain commas and normal punctuation."
    )
    database_url: Optional[str] = Field(
        default=None,
        description="Optional: Database connection URL"
    )
    schema_file: Optional[str] = Field(
        default=None,
        description="Optional: Path to schema file"
    )
    use_context: bool = Field(
        default=True,
        description="Optional: Use semantic search for similar queries"
    )
    limit: int = Field(
        default=100,
        description="Optional: Maximum number of rows per query",
        ge=1,
        le=1000
    )


class MultiQuestionResponse(BaseModel):
    """Response schema for multiple questions

    Returns execution_details where each row is an array containing an object with all details:
    {
        "execution_details": {
            "row1": [{
                "generation_time": 0.5,
                "execution_success": true,
                "row_count": 10,
                "execution_time": 0.3,
                "columns": ["col1", "col2"],
                "sql_queries": {"row1": "SELECT..."},
                "vega_lite_spec": {...}
            }],
            "row2": [{...}]
        }
    }
    """

    execution_details: Dict[str, List[Dict[str, Any]]] = Field(
        ...,
        description="Execution details for each row as array with single object containing all metadata, SQL queries, and vega specs"
    )
