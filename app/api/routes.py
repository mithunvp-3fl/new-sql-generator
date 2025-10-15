from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List

from app.schemas.schemas import (
    SQLQueryRequest,
    SQLQueryResponse,
    SQLQueryHistory,
    SchemaRequest,
    SchemaResponse,
    SimilarQueryRequest,
    HealthResponse,
    SchemaExportRequest,
    SchemaExportResponse,
    ExecuteSQLRequest,
    ExecuteSQLResponse,
    GenerateAndExecuteRequest,
    GenerateAndExecuteResponse,
    MultiQuestionRequest,
    MultiQuestionResponse
)
from app.models.database import SQLQuery, DatabaseConnection
from app.services.sql_generator import SQLGeneratorService
from app.services.sql_executor import SQLExecutorService
from app.services.redis_cache import RedisCacheService
from app.utils.schema_generator import DatabaseSchemaGenerator
from app.core.config import get_settings

router = APIRouter()
settings = get_settings()

# Initialize services
db_conn = DatabaseConnection(settings.database_url)

# Initialize Redis cache
redis_cache = None
if settings.use_redis_cache:
    redis_cache = RedisCacheService(
        host=settings.redis_host,
        port=settings.redis_port,
        password=settings.redis_password,
        db=settings.redis_db,
        ttl=settings.redis_ttl
    )

sql_generator = SQLGeneratorService(
    settings.openai_api_key,
    settings.openai_model,
    redis_cache
)


def get_db():
    """Dependency for database session"""
    db = db_conn.SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": settings.api_version,
        "timestamp": datetime.utcnow()
    }


@router.post("/generate-sql", response_model=SQLQueryResponse)
async def generate_sql(
    request: SQLQueryRequest,
    db: Session = Depends(get_db)
):
    """
    Generate SQL query from natural language question AND execute it

    This endpoint:
    1. Loads schema from local file (if available) or database
    2. Finds similar queries using semantic search (if enabled)
    3. Generates SQL using OpenAI (only sends the question + context)
    4. Executes the SQL query on the database using JDBC
    5. Returns both the SQL and the results
    6. Stores the query and response
    7. Indexes it for future semantic searches

    Note: Schema and similar queries are loaded locally and never sent to OpenAI.
    Only the question and the formatted context string are sent to the API.
    """
    import os
    import time

    total_start = time.time()

    try:
        # Use provided database URL or default
        database_url = request.database_url or settings.database_url

        # Determine schema file to use
        schema_file = request.schema_file

        # If no schema file provided, use default if setting is enabled
        if not schema_file and settings.use_schema_file_by_default:
            default_file = settings.default_schema_file
            # Check if it's a pattern or direct file
            if '*' in default_file or '?' in default_file or ',' in default_file:
                # It's a pattern, use it directly
                schema_file = default_file
                print(f"Using schema pattern: {default_file}")
            elif os.path.exists(default_file):
                # Direct file exists
                schema_file = default_file
                print(f"Using default schema file: {default_file}")
            else:
                print(f"Default schema file not found: {default_file}")
                print("Will connect to database instead")

        # STEP 1: Generate SQL with context (all local, only question sent to OpenAI)
        result = sql_generator.generate_with_context(
            question=request.question,
            database_url=database_url,
            use_semantic_search=request.use_context,
            max_similar_queries=request.max_context_results,
            schema_file=schema_file
        )

        generated_sql = result["sql_query"]
        generation_time = result["execution_time"]

        # Store in database (LLM responses are cached in Redis, not DB)
        sql_query_record = SQLQuery(
            question=request.question,
            sql_query=generated_sql,
            database_schema=result["schema_context"],
            execution_time=generation_time,
            success=1
        )
        db.add(sql_query_record)
        db.commit()
        db.refresh(sql_query_record)

        # Semantic search has been removed - queries are now stored only in database

        # STEP 2: Execute SQL using JDBC
        executor = SQLExecutorService(
            jdbc_driver_class=settings.jdbc_driver_class,
            jdbc_url=settings.jdbc_url,
            username=settings.mysql_user,
            password=settings.mysql_password,
            jdbc_driver_path=settings.jdbc_driver_path
        )

        # Safety check
        safety_check = executor.is_safe_query(generated_sql)
        if not safety_check["safe"]:
            # Return SQL but don't execute
            return {
                "sql_query": generated_sql,
                "question": request.question,
                "generation_time": generation_time,
                "similar_queries": result["similar_queries"],
                "execution_success": False,
                "data": [],
                "columns": [],
                "row_count": 0,
                "sql_execution_time": 0,
                "execution_error": f"Generated query is unsafe: {safety_check['reason']}",
                "vega_lite_spec": result.get("vega_lite_spec"),
                "total_time": time.time() - total_start
            }

        # Execute the query
        exec_result = executor.execute_query(generated_sql, limit=request.limit)

        # Embed data into Vega-Lite spec if visualization exists and query succeeded
        vega_spec = result.get("vega_lite_spec")
        if vega_spec and exec_result["success"] and exec_result["data"]:
            vega_spec = sql_generator.embed_data_in_vega_spec(
                vega_spec,
                exec_result["data"],
                exec_result["columns"],
                request.question
            )

        total_time = time.time() - total_start

        return {
            "sql_query": generated_sql,
            "question": request.question,
            "generation_time": generation_time,
            "similar_queries": result["similar_queries"],
            "execution_success": exec_result["success"],
            "data": exec_result["data"],
            "columns": exec_result["columns"],
            "row_count": exec_result["row_count"],
            "sql_execution_time": exec_result["execution_time"],
            "execution_error": exec_result["error"],
            "vega_lite_spec": vega_spec,
            "total_time": total_time
        }

    except Exception as e:
        # Store error in database
        try:
            sql_query_record = SQLQuery(
                question=request.question,
                sql_query="",
                error_message=str(e),
                success=0
            )
            db.add(sql_query_record)
            db.commit()
        except:
            pass

        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


@router.get("/history", response_model=List[SQLQueryHistory])
async def get_query_history(
    limit: int = 10,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """Get query history"""
    queries = db.query(SQLQuery)\
        .order_by(SQLQuery.created_at.desc())\
        .offset(offset)\
        .limit(limit)\
        .all()

    return queries


@router.get("/history/{query_id}", response_model=SQLQueryHistory)
async def get_query_by_id(
    query_id: int,
    db: Session = Depends(get_db)
):
    """Get specific query by ID"""
    query = db.query(SQLQuery).filter(SQLQuery.id == query_id).first()

    if not query:
        raise HTTPException(status_code=404, detail="Query not found")

    return query


@router.post("/schema", response_model=SchemaResponse)
async def get_database_schema(request: SchemaRequest):
    """
    Extract and return database schema

    - If no database_url provided, uses the configured MySQL database
    - If no tables list provided, returns schema for all tables
    - If tables list provided, returns schema only for those specific tables
    """
    try:
        # Use provided database URL or default to configured MySQL
        database_url = request.database_url or settings.database_url

        schema_gen = DatabaseSchemaGenerator(database_url)
        schema_gen.connect()

        # Generate schema for specific tables or all tables
        schema_text = schema_gen.generate_schema_context(request.tables)
        schema_json = schema_gen.get_schema_json(request.tables)

        return {
            "schema_text": schema_text,
            "json_schema": schema_json
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error extracting schema: {str(e)}")


# Similar queries endpoint removed - semantic search has been disabled


@router.get("/stats")
async def get_statistics(db: Session = Depends(get_db)):
    """Get statistics about the system"""
    total_queries = db.query(SQLQuery).count()
    successful_queries = db.query(SQLQuery).filter(SQLQuery.success == 1).count()
    failed_queries = db.query(SQLQuery).filter(SQLQuery.success == 0).count()

    return {
        "total_queries": total_queries,
        "successful_queries": successful_queries,
        "failed_queries": failed_queries,
        "success_rate": successful_queries / total_queries if total_queries > 0 else 0
    }


@router.post("/schema/export", response_model=SchemaExportResponse)
async def export_schema_to_file(request: SchemaExportRequest):
    """
    Export database schema to a JSON file

    This endpoint connects to the database, extracts the schema, and saves it to a file
    in the schemas/ directory. The saved schema can later be used instead of connecting
    to the database each time.

    - If no database_url provided, uses the configured database
    - If no tables list provided, exports schema for all tables
    - If no file_name provided, generates a name based on timestamp
    """
    try:
        import os
        from datetime import datetime

        # Use provided database URL or default
        database_url = request.database_url or settings.database_url

        # Generate file name if not provided
        if request.file_name:
            file_name = request.file_name if request.file_name.endswith('.json') else f"{request.file_name}.json"
        else:
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            file_name = f"schema_{timestamp}.json"

        # Create full path
        schemas_dir = os.path.join(os.getcwd(), "schemas")
        os.makedirs(schemas_dir, exist_ok=True)
        file_path = os.path.join(schemas_dir, file_name)

        # Connect and export schema
        schema_gen = DatabaseSchemaGenerator(database_url)
        schema_gen.connect()

        # Save schema to file
        saved_path = schema_gen.save_schema_to_file(file_path, request.tables)

        # Get schema info from cached schema (which has metadata)
        schema_info = schema_gen.cached_schema

        return {
            "message": "Schema exported successfully",
            "file_path": saved_path,
            "total_tables": schema_info["total_tables"],
            "exported_at": schema_info["metadata"]["exported_at"]
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error exporting schema: {str(e)}")


@router.post("/execute-sql", response_model=ExecuteSQLResponse)
async def execute_sql(request: ExecuteSQLRequest):
    """
    Execute a SQL query and return results

    **Safety Features:**
    - Only SELECT queries allowed by default
    - Automatic LIMIT added if not present
    - Query validation before execution
    - Configurable row limit (max 1000)

    **Use Cases:**
    - Execute pre-generated SQL queries
    - Test SQL queries manually
    - Verify query results

    **Example:**
    ```
    POST /execute-sql
    {
        "sql_query": "SELECT * FROM users WHERE status = 'active' LIMIT 10"
    }
    ```
    """
    try:
        # Initialize executor with JDBC
        executor = SQLExecutorService(
            jdbc_driver_class=settings.jdbc_driver_class,
            jdbc_url=settings.jdbc_url,
            username=settings.mysql_user,
            password=settings.mysql_password,
            jdbc_driver_path=settings.jdbc_driver_path
        )

        # Safety check
        safety_check = executor.is_safe_query(request.sql_query)
        if not safety_check["safe"]:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": "Unsafe query rejected",
                    "reason": safety_check["reason"],
                    "recommendation": safety_check["recommendation"]
                }
            )

        # Execute query
        result = executor.execute_query(request.sql_query, limit=request.limit)

        return {
            **result,
            "sql_query": request.sql_query
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error executing SQL: {str(e)}")


@router.post("/generate-and-execute", response_model=GenerateAndExecuteResponse)
async def generate_and_execute(
    request: GenerateAndExecuteRequest,
    db: Session = Depends(get_db)
):
    """
    Generate SQL from question AND execute it - All in one call!

    **This is the main endpoint you'll use:**
    1. Takes your natural language question
    2. Generates SQL query (using smart table selection)
    3. Executes the query on your database
    4. Returns both the SQL and the results

    **Simple Example:**
    ```
    POST /generate-and-execute
    {
        "question": "Show all active users"
    }
    ```

    **Response includes:**
    - Generated SQL query
    - Execution results (actual data from database)
    - Performance metrics
    - Similar queries from history

    **Safety:**
    - Only SELECT queries generated
    - Automatic LIMIT applied
    - Query validation before execution
    """
    import os
    import time

    total_start = time.time()

    try:
        # Use provided database URL or default
        database_url = request.database_url or settings.database_url

        # Determine schema file to use
        schema_file = request.schema_file
        if not schema_file and settings.use_schema_file_by_default:
            default_file = settings.default_schema_file
            # Check if it's a pattern or direct file
            if '*' in default_file or '?' in default_file or ',' in default_file:
                schema_file = default_file
            elif os.path.exists(default_file):
                schema_file = default_file

        # STEP 1: Generate SQL
        gen_result = sql_generator.generate_with_context(
            question=request.question,
            database_url=database_url,
            use_semantic_search=request.use_context,
            max_similar_queries=3,
            schema_file=schema_file
        )

        generated_sql = gen_result["sql_query"]
        generation_time = gen_result["execution_time"]

        # Store in database (LLM responses are cached in Redis, not DB)
        sql_query_record = SQLQuery(
            question=request.question,
            sql_query=generated_sql,
            database_schema=gen_result["schema_context"],
            execution_time=generation_time,
            success=1
        )
        db.add(sql_query_record)
        db.commit()
        db.refresh(sql_query_record)

        # Semantic search has been removed - queries are now stored only in database

        # STEP 2: Execute SQL using JDBC
        executor = SQLExecutorService(
            jdbc_driver_class=settings.jdbc_driver_class,
            jdbc_url=settings.jdbc_url,
            username=settings.mysql_user,
            password=settings.mysql_password,
            jdbc_driver_path=settings.jdbc_driver_path
        )

        # Safety check
        safety_check = executor.is_safe_query(generated_sql)
        if not safety_check["safe"]:
            # Still return the generated SQL but don't execute
            return {
                "sql_query": generated_sql,
                "question": request.question,
                "generation_time": generation_time,
                "execution_success": False,
                "data": [],
                "columns": [],
                "row_count": 0,
                "execution_time": 0,
                "execution_error": f"Generated query is unsafe: {safety_check['reason']}",
                "vega_lite_spec": gen_result.get("vega_lite_spec"),
                "similar_queries": gen_result["similar_queries"],
                "total_time": time.time() - total_start
            }

        # Execute the query
        exec_result = executor.execute_query(generated_sql, limit=request.limit)

        # Embed data into Vega-Lite spec if visualization exists and query succeeded
        vega_spec = gen_result.get("vega_lite_spec")
        if vega_spec and exec_result["success"] and exec_result["data"]:
            vega_spec = sql_generator.embed_data_in_vega_spec(
                vega_spec,
                exec_result["data"],
                exec_result["columns"],
                request.question
            )

        total_time = time.time() - total_start

        return {
            "sql_query": generated_sql,
            "question": request.question,
            "generation_time": generation_time,
            "execution_success": exec_result["success"],
            "data": exec_result["data"],
            "columns": exec_result["columns"],
            "row_count": exec_result["row_count"],
            "execution_time": exec_result["execution_time"],
            "execution_error": exec_result["error"],
            "vega_lite_spec": vega_spec,
            "similar_queries": gen_result["similar_queries"],
            "total_time": total_time
        }

    except Exception as e:
        # Store error in database
        try:
            sql_query_record = SQLQuery(
                question=request.question,
                sql_query="",
                error_message=str(e),
                success=0
            )
            db.add(sql_query_record)
            db.commit()
        except:
            pass

        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


@router.post("/multi-question", response_model=MultiQuestionResponse)
async def process_multi_questions(
    request: MultiQuestionRequest,
    db: Session = Depends(get_db)
):
    """
    Process multiple questions with row identifiers and return results grouped by row ID

    **Row identifiers are embedded naturally in the question text!**

    **Input Format (Natural Language):**
    ```json
    {
        "questions": "first row show all active users with name, email, second row count orders from last month by status, third row get top 10 products by revenue, price"
    }
    ```

    Or using numeric format:
    ```json
    {
        "questions": "1st row show products with price > 100, status = active, 2nd row sum revenue by month, year, 3rd row count defects"
    }
    ```

    Or as a structured list:
    ```json
    {
        "questions": [
            {"row_id": "row1", "question": "Show all active users"},
            {"row_id": "row2", "question": "Count orders from last month"}
        ]
    }
    ```

    **Supported row formats:** first row, second row, 1st row, 2nd row, row1, row2, etc.
    **Note:** Questions can contain commas and normal punctuation!

    **Output Format:**
    ```json
    {
        "execution_details": {
            "row1": [{
                "generation_time": 0.5,
                "execution_success": true,
                "row_count": 10,
                "execution_time": 0.3,
                "columns": ["col1", "col2"],
                "sql_queries": {
                    "row1": "SELECT ..."
                },
                "vega_lite_spec": {...}
            }],
            "row2": [{
                "generation_time": 0.4,
                "execution_success": true,
                "row_count": 5,
                "execution_time": 0.2,
                "columns": ["col1"],
                "sql_queries": {
                    "row2": "SELECT ..."
                },
                "vega_lite_spec": {...}
            }]
        }
    }
    ```

    **Features:**
    - Processes multiple questions in a single request
    - Each question is identified by a row ID (row1, row2, etc.)
    - Returns execution details as array with single object per row
    - SQL queries nested within each row's execution details
    - Includes vega specs, timing, columns, and error info
    - Continues processing even if individual queries fail
    """
    import os
    import time

    total_start = time.time()

    try:
        # Parse the questions
        parsed_questions = sql_generator.parse_multi_questions(request.questions)

        if not parsed_questions:
            raise HTTPException(
                status_code=400,
                detail="No valid questions found. Use format: 'first row question1, second row question2'"
            )

        # Print the number of rows/questions parsed from user prompt
        print(f"\n{'='*80}")
        print(f"Multi-Question Request Summary")
        print(f"{'='*80}")
        print(f"Total questions parsed: {len(parsed_questions)}")
        print(f"Row identifiers: {', '.join([q['row_id'] for q in parsed_questions])}")
        print(f"\nQuestions breakdown:")
        for i, item in enumerate(parsed_questions, 1):
            print(f"  {i}. [{item['row_id']}] {item['question'][:80]}{'...' if len(item['question']) > 80 else ''}")
        print(f"{'='*80}\n")

        # Use provided database URL or default
        database_url = request.database_url or settings.database_url

        # Determine schema file to use
        schema_file = request.schema_file
        if not schema_file and settings.use_schema_file_by_default:
            default_file = settings.default_schema_file
            if '*' in default_file or '?' in default_file or ',' in default_file:
                schema_file = default_file
            elif os.path.exists(default_file):
                schema_file = default_file

        # Initialize response structures
        execution_details = {}  # row_id -> array with single object containing all details

        # Initialize executor once for all queries
        executor = SQLExecutorService(
            jdbc_driver_class=settings.jdbc_driver_class,
            jdbc_url=settings.jdbc_url,
            username=settings.mysql_user,
            password=settings.mysql_password,
            jdbc_driver_path=settings.jdbc_driver_path
        )

        # Process each question
        for item in parsed_questions:
            row_id = item["row_id"]
            question = item["question"]

            try:
                # Generate SQL
                gen_result = sql_generator.generate_with_context(
                    question=question,
                    database_url=database_url,
                    use_semantic_search=request.use_context,
                    max_similar_queries=3,
                    schema_file=schema_file
                )

                generated_sql = gen_result["sql_query"]
                generation_time = gen_result["execution_time"]

                # Print LLM response info
                print(f"[{row_id}] LLM responded in {generation_time:.3f}s")
                print(f"[{row_id}] Generated SQL: {generated_sql[:100]}{'...' if len(generated_sql) > 100 else ''}")

                # Store in database
                sql_query_record = SQLQuery(
                    question=question,
                    sql_query=generated_sql,
                    database_schema=gen_result["schema_context"],
                    execution_time=generation_time,
                    success=1
                )
                db.add(sql_query_record)
                db.commit()

                # Safety check
                safety_check = executor.is_safe_query(generated_sql)
                if not safety_check["safe"]:
                    # Mark as error
                    execution_details[row_id] = [{
                        "generation_time": generation_time,
                        "execution_success": False,
                        "row_count": 0,
                        "execution_time": 0,
                        "columns": [],
                        "sql_queries": {row_id: generated_sql},
                        "vega_lite_spec": gen_result.get("vega_lite_spec")
                    }]
                    continue

                # Execute the query
                exec_result = executor.execute_query(generated_sql, limit=request.limit)

                # Get vega-lite spec from generation result
                vega_spec = gen_result.get("vega_lite_spec")

                # Embed data into Vega-Lite spec if visualization exists and query succeeded
                if vega_spec and exec_result["success"] and exec_result["data"]:
                    vega_spec = sql_generator.embed_data_in_vega_spec(
                        vega_spec,
                        exec_result["data"],
                        exec_result["columns"],
                        question
                    )

                # Store results in new structure
                execution_details[row_id] = [{
                    "generation_time": generation_time,
                    "execution_success": exec_result["success"],
                    "row_count": exec_result["row_count"],
                    "execution_time": exec_result["execution_time"],
                    "columns": exec_result["columns"],
                    "sql_queries": {row_id: generated_sql},
                    "vega_lite_spec": vega_spec
                }]

            except Exception as e:
                # Handle individual question failure
                execution_details[row_id] = [{
                    "generation_time": 0,
                    "execution_success": False,
                    "row_count": 0,
                    "execution_time": 0,
                    "columns": [],
                    "sql_queries": {row_id: ""},
                    "vega_lite_spec": None
                }]

                # Store error in database
                try:
                    sql_query_record = SQLQuery(
                        question=question,
                        sql_query="",
                        error_message=str(e),
                        success=0
                    )
                    db.add(sql_query_record)
                    db.commit()
                except:
                    pass

        # Print final summary
        print(f"\n{'='*80}")
        print(f"Multi-Question Processing Complete")
        print(f"{'='*80}")
        print(f"Total questions: {len(parsed_questions)}")
        print(f"\nResults summary:")
        for row_id in sorted(execution_details.keys()):
            details = execution_details[row_id][0]  # Get the single object from the array
            row_count = details['row_count']
            status = "✓" if details['execution_success'] else "✗"
            print(f"  {status} {row_id}: {row_count} rows returned ({details['execution_time']:.3f}s)")
        print(f"{'='*80}\n")

        return {
            "execution_details": execution_details
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing multi-question request: {str(e)}")
