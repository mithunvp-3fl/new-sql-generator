"""
SQL Executor Service - Executes SQL queries against the database using JDBC (JayDeBeApi)
"""

from typing import List, Dict, Any, Optional
import time
import logging
from app.services.jdbc_connection import JDBCConnectionService

logger = logging.getLogger(__name__)


class SQLExecutorService:
    """Service for executing SQL queries against the database using JDBC"""

    def __init__(
        self,
        database_url: str = None,
        jdbc_driver_class: str = None,
        jdbc_url: str = None,
        username: str = None,
        password: str = None,
        jdbc_driver_path: str = None
    ):
        """
        Initialize SQL executor with JDBC connection

        Args:
            database_url: Legacy SQLAlchemy URL (will be parsed if JDBC params not provided)
            jdbc_driver_class: JDBC driver class (e.g., 'com.mysql.cj.jdbc.Driver')
            jdbc_url: JDBC connection URL (e.g., 'jdbc:mysql://localhost:3306/dbname')
            username: Database username
            password: Database password
            jdbc_driver_path: Path to JDBC driver JAR file
        """
        # If JDBC parameters are provided directly, use them
        if jdbc_driver_class and jdbc_url and username and password:
            self.jdbc_driver_class = jdbc_driver_class
            self.jdbc_url = jdbc_url
            self.username = username
            self.password = password
            self.jdbc_driver_path = jdbc_driver_path
        else:
            # Parse from database_url (SQLAlchemy format)
            self._parse_database_url(database_url)

        self.jdbc_service: Optional[JDBCConnectionService] = None

    def _parse_database_url(self, database_url: str) -> None:
        """
        Parse SQLAlchemy database URL and convert to JDBC format

        Args:
            database_url: SQLAlchemy connection URL
                Format: mysql+mysqlconnector://user:password@host:port/database
        """
        try:
            # Parse SQLAlchemy URL
            from urllib.parse import urlparse

            # Remove the dialect prefix (mysql+mysqlconnector:// -> mysql://)
            url = database_url.replace('mysql+mysqlconnector://', 'mysql://')
            parsed = urlparse(url)

            self.username = parsed.username or 'root'
            self.password = parsed.password or ''
            host = parsed.hostname or 'localhost'
            port = parsed.port or 3306
            database = parsed.path.lstrip('/') if parsed.path else ''

            # Construct JDBC URL
            self.jdbc_url = f"jdbc:mysql://{host}:{port}/{database}?useSSL=false&allowPublicKeyRetrieval=true"
            self.jdbc_driver_class = "com.mysql.cj.jdbc.Driver"
            self.jdbc_driver_path = None  # Will be set from config

            logger.info(f"Parsed JDBC URL: {self.jdbc_url}")

        except Exception as e:
            logger.error(f"Failed to parse database URL: {str(e)}")
            raise

    def connect(self) -> None:
        """Connect to the database using JDBC"""
        if not self.jdbc_service:
            self.jdbc_service = JDBCConnectionService(
                jdbc_driver_class=self.jdbc_driver_class,
                jdbc_url=self.jdbc_url,
                username=self.username,
                password=self.password,
                jdbc_driver_path=self.jdbc_driver_path
            )
            self.jdbc_service.connect()

    def execute_query(
        self,
        sql_query: str,
        limit: Optional[int] = 100,
        timeout: Optional[int] = 30
    ) -> Dict[str, Any]:
        """
        Execute SQL query using JDBC and return results

        Args:
            sql_query: SQL query to execute
            limit: Maximum number of rows to return (safety limit)
            timeout: Query timeout in seconds (not currently used with JayDeBeApi)

        Returns:
            Dict containing:
                - success: bool
                - data: List of rows (as dicts)
                - columns: List of column names
                - row_count: Number of rows returned
                - execution_time: Time taken to execute
                - error: Error message if failed
        """
        start_time = time.time()

        try:
            # Connect if not already connected
            if not self.jdbc_service:
                self.connect()

            # Safety check - add LIMIT if not present for SELECT queries
            sql_query_upper = sql_query.strip().upper()
            if sql_query_upper.startswith('SELECT') and 'LIMIT' not in sql_query_upper:
                sql_query = f"{sql_query.rstrip(';')} LIMIT {limit}"

            # Execute query using JDBC
            result = self.jdbc_service.execute_query(sql_query)

            # Add execution time
            execution_time = time.time() - start_time
            result["execution_time"] = execution_time

            return result

        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"Query execution failed: {str(e)}")

            return {
                "success": False,
                "data": [],
                "columns": [],
                "row_count": 0,
                "execution_time": execution_time,
                "error": str(e)
            }

    def execute_multiple_queries(
        self,
        queries: List[str],
        limit: Optional[int] = 100
    ) -> List[Dict[str, Any]]:
        """
        Execute multiple SQL queries

        Args:
            queries: List of SQL queries to execute
            limit: Maximum number of rows per query

        Returns:
            List of execution results for each query
        """
        results = []
        for query in queries:
            result = self.execute_query(query, limit)
            results.append(result)
        return results

    def validate_query(self, sql_query: str) -> Dict[str, Any]:
        """
        Validate SQL query without executing it using JDBC

        Args:
            sql_query: SQL query to validate

        Returns:
            Dict with validation result
        """
        try:
            if not self.jdbc_service:
                self.connect()

            # Try to prepare the query (explain plan)
            explain_query = f"EXPLAIN {sql_query}"
            result = self.jdbc_service.execute_query(explain_query)

            if result["success"]:
                return {
                    "valid": True,
                    "error": None
                }
            else:
                return {
                    "valid": False,
                    "error": result["error"]
                }

        except Exception as e:
            return {
                "valid": False,
                "error": str(e)
            }

    def is_safe_query(self, sql_query: str) -> Dict[str, Any]:
        """
        Check if query is safe to execute (basic safety checks)

        Args:
            sql_query: SQL query to check

        Returns:
            Dict with safety check result
        """
        sql_upper = sql_query.upper().strip()

        # List of potentially dangerous operations (as regex patterns with word boundaries)
        import re
        dangerous_patterns = [
            r'\bDROP\s+',           # DROP TABLE, DROP DATABASE, etc.
            r'\bTRUNCATE\s+',       # TRUNCATE TABLE
            r'\bDELETE\s+FROM\b',   # DELETE FROM
            r'\bALTER\s+',          # ALTER TABLE, ALTER DATABASE
            r'\bCREATE\s+',         # CREATE TABLE, CREATE DATABASE (not created_at)
            r'\bGRANT\s+',          # GRANT privileges
            r'\bREVOKE\s+',         # REVOKE privileges
            r'\bEXEC\s*\(',         # EXEC() function
            r'\bEXECUTE\s+',        # EXECUTE statement
            r'\bSHUTDOWN\b',        # SHUTDOWN command
            r'\bKILL\s+'            # KILL process
        ]

        # Check for dangerous keywords using regex patterns
        for pattern in dangerous_patterns:
            if re.search(pattern, sql_upper):
                keyword = pattern.replace(r'\b', '').replace(r'\s+', ' ').replace(r'\s*\(', '(').strip()
                return {
                    "safe": False,
                    "reason": f"Query contains potentially dangerous keyword: {keyword}",
                    "recommendation": "Only SELECT queries are allowed by default"
                }

        # Must start with SELECT or WITH (for CTEs) - read-only queries only
        if not (sql_upper.startswith('SELECT') or sql_upper.startswith('WITH')):
            return {
                "safe": False,
                "reason": "Only SELECT queries (including CTEs with WITH clause) are allowed",
                "recommendation": "Query must start with SELECT or WITH"
            }

        # If query starts with WITH, ensure it's a CTE that contains SELECT
        if sql_upper.startswith('WITH'):
            if 'SELECT' not in sql_upper:
                return {
                    "safe": False,
                    "reason": "WITH clause must contain a SELECT statement",
                    "recommendation": "CTEs must be read-only SELECT queries"
                }

        return {
            "safe": True,
            "reason": None
        }

    def close(self) -> None:
        """Close JDBC database connection"""
        if self.jdbc_service:
            self.jdbc_service.close()
            self.jdbc_service = None
