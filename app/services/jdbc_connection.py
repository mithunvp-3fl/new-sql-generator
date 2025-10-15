"""
JDBC Connection Service using JayDeBeApi

This service provides true JDBC connectivity using Java JDBC drivers via JPype.
"""

import jaydebeapi
import os
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)


class JDBCConnectionService:
    """Service for managing JDBC connections using JayDeBeApi"""

    def __init__(
        self,
        jdbc_driver_class: str,
        jdbc_url: str,
        username: str,
        password: str,
        jdbc_driver_path: Optional[str] = None
    ):
        """
        Initialize JDBC connection service

        Args:
            jdbc_driver_class: JDBC driver class name (e.g., 'com.mysql.cj.jdbc.Driver')
            jdbc_url: JDBC connection URL (e.g., 'jdbc:mysql://localhost:3306/dbname')
            username: Database username
            password: Database password
            jdbc_driver_path: Path to JDBC driver JAR file (e.g., './drivers/mysql-connector-j-8.0.33.jar')
        """
        self.jdbc_driver_class = jdbc_driver_class
        self.jdbc_url = jdbc_url
        self.username = username
        self.password = password
        self.jdbc_driver_path = jdbc_driver_path
        self.connection = None

    def connect(self) -> jaydebeapi.Connection:
        """
        Establish JDBC connection

        Returns:
            jaydebeapi.Connection object

        Raises:
            Exception if connection fails
        """
        try:
            # Prepare JDBC driver path
            jars = None
            if self.jdbc_driver_path:
                if not os.path.exists(self.jdbc_driver_path):
                    logger.warning(f"JDBC driver not found at: {self.jdbc_driver_path}")
                    logger.warning("Attempting to connect without explicit driver path...")
                else:
                    jars = self.jdbc_driver_path

            # Connect using JayDeBeApi
            self.connection = jaydebeapi.connect(
                self.jdbc_driver_class,
                self.jdbc_url,
                [self.username, self.password],
                jars=jars
            )

            logger.info(f"[OK] JDBC connection established: {self.jdbc_url}")
            return self.connection

        except Exception as e:
            logger.error(f"[ERROR] Failed to establish JDBC connection: {str(e)}")
            raise

    def get_connection(self) -> jaydebeapi.Connection:
        """
        Get active connection or create new one

        Returns:
            jaydebeapi.Connection object
        """
        if not self.connection:
            self.connect()
        return self.connection

    def execute_query(
        self,
        sql_query: str,
        params: Optional[tuple] = None
    ) -> Dict[str, Any]:
        """
        Execute SQL query and return results

        Args:
            sql_query: SQL query to execute
            params: Optional query parameters

        Returns:
            Dict containing:
                - success: bool
                - data: List of rows (as dicts)
                - columns: List of column names
                - row_count: Number of rows returned
                - error: Error message if failed
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()

            # Execute query
            if params:
                cursor.execute(sql_query, params)
            else:
                cursor.execute(sql_query)

            # Check if query returns results
            if cursor.description:
                # Get column names
                columns = [desc[0] for desc in cursor.description]

                # Fetch all rows
                rows = cursor.fetchall()

                # Convert rows to list of dicts
                data = []
                for row in rows:
                    row_dict = {}
                    for i, col in enumerate(columns):
                        value = row[i]
                        # Convert non-serializable types
                        if hasattr(value, 'isoformat'):
                            value = value.isoformat()
                        elif isinstance(value, bytes):
                            value = value.decode('utf-8', errors='replace')
                        row_dict[col] = value
                    data.append(row_dict)

                cursor.close()

                return {
                    "success": True,
                    "data": data,
                    "columns": columns,
                    "row_count": len(data),
                    "error": None
                }
            else:
                # Query doesn't return rows (INSERT, UPDATE, DELETE, etc.)
                row_count = cursor.rowcount
                cursor.close()

                return {
                    "success": True,
                    "data": [],
                    "columns": [],
                    "row_count": row_count,
                    "error": None,
                    "message": f"Query executed successfully. {row_count} rows affected."
                }

        except Exception as e:
            logger.error(f"Query execution error: {str(e)}")
            return {
                "success": False,
                "data": [],
                "columns": [],
                "row_count": 0,
                "error": str(e)
            }

    def test_connection(self) -> bool:
        """
        Test if JDBC connection is working

        Returns:
            True if connection works, False otherwise
        """
        try:
            result = self.execute_query("SELECT 1")
            return result["success"]
        except Exception as e:
            logger.error(f"Connection test failed: {str(e)}")
            return False

    def close(self) -> None:
        """Close JDBC connection"""
        if self.connection:
            try:
                self.connection.close()
                logger.info("[OK] JDBC connection closed")
            except Exception as e:
                logger.error(f"Error closing connection: {str(e)}")
            finally:
                self.connection = None

    def __enter__(self):
        """Context manager entry"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()
