from typing import Dict, List, Any, Optional
from sqlalchemy import create_engine, inspect, MetaData
from sqlalchemy.engine import Engine
import json
import os
from pathlib import Path
from datetime import datetime
from app.utils.smart_schema_selector import SmartSchemaSelector


class DatabaseSchemaGenerator:
    """Generate database schema information for SQL generation context"""

    def __init__(self, database_url: str, schema_file: Optional[str] = None):
        self.database_url = database_url
        self.engine: Engine = None
        self.schema_file = schema_file
        self.cached_schema = None

    def connect(self, database_url: str = None) -> None:
        """Connect to the database"""
        url = database_url or self.database_url
        self.engine = create_engine(url)

    def get_tables(self) -> List[str]:
        """Get all table names from the database"""
        if not self.engine:
            raise ValueError("Database engine not initialized. Call connect() first.")

        inspector = inspect(self.engine)
        return inspector.get_table_names()

    def get_table_schema(self, table_name: str) -> Dict[str, Any]:
        """Get detailed schema information for a specific table"""
        if not self.engine:
            raise ValueError("Database engine not initialized. Call connect() first.")

        inspector = inspect(self.engine)

        # Get columns
        columns = []
        for column in inspector.get_columns(table_name):
            columns.append({
                "name": column["name"],
                "type": str(column["type"]),
                "nullable": column["nullable"],
                "default": column.get("default"),
                "primary_key": column.get("primary_key", False),
            })

        # Get primary keys
        pk_constraint = inspector.get_pk_constraint(table_name)
        primary_keys = pk_constraint.get("constrained_columns", [])

        # Get foreign keys
        foreign_keys = []
        for fk in inspector.get_foreign_keys(table_name):
            foreign_keys.append({
                "constrained_columns": fk["constrained_columns"],
                "referred_table": fk["referred_table"],
                "referred_columns": fk["referred_columns"],
            })

        # Get indexes
        indexes = []
        for idx in inspector.get_indexes(table_name):
            indexes.append({
                "name": idx["name"],
                "columns": idx["column_names"],
                "unique": idx.get("unique", False),
            })

        return {
            "table_name": table_name,
            "columns": columns,
            "primary_keys": primary_keys,
            "foreign_keys": foreign_keys,
            "indexes": indexes,
        }

    def get_full_schema(self, specific_tables: List[str] = None) -> Dict[str, Any]:
        """Get complete database schema or schema for specific tables

        Args:
            specific_tables: Optional list of table names to get schema for.
                           If None, gets schema for all tables.
        """
        if specific_tables:
            # Validate that requested tables exist
            all_tables = self.get_tables()
            tables = [t for t in specific_tables if t in all_tables]

            # Log warning for non-existent tables
            missing_tables = set(specific_tables) - set(tables)
            if missing_tables:
                print(f"Warning: Tables not found in database: {', '.join(missing_tables)}")
        else:
            tables = self.get_tables()

        schema = {
            "database": self.database_url,
            "tables": {},
            "total_tables": len(tables)
        }

        for table in tables:
            schema["tables"][table] = self.get_table_schema(table)

        return schema

    def generate_schema_context(
        self,
        specific_tables: List[str] = None,
        question: str = None,
        use_smart_selection: bool = True,
        max_tables: int = 10
    ) -> str:
        """Generate a formatted schema context string for LLM prompts

        Args:
            specific_tables: Optional list of table names to generate schema for.
                           If None, generates schema for all tables.
            question: Optional question to intelligently select relevant tables
            use_smart_selection: Whether to use smart table selection based on question
            max_tables: Maximum number of tables to include when using smart selection
        """
        # Smart table selection if question is provided and no specific tables
        if question and not specific_tables and use_smart_selection:
            all_tables = self.get_tables()
            selector = SmartSchemaSelector(all_tables)
            specific_tables = selector.select_relevant_tables(question, max_tables)
            print(f"Smart selection: {len(specific_tables)} tables from {len(all_tables)} total")
            print(f"Selected: {', '.join(specific_tables)}")

        schema = self.get_full_schema(specific_tables)
        context_parts = ["Database Schema:\n"]

        if specific_tables:
            context_parts.append(f"Relevant tables: {', '.join(specific_tables)}")
            context_parts.append(f"Tables shown: {schema['total_tables']}\n")

        for table_name, table_info in schema["tables"].items():
            context_parts.append(f"\nTable: {table_name}")

            # Columns
            context_parts.append("Columns:")
            for col in table_info["columns"]:
                pk_marker = " (PRIMARY KEY)" if col["name"] in table_info["primary_keys"] else ""
                nullable = "NULL" if col["nullable"] else "NOT NULL"
                context_parts.append(
                    f"  - {col['name']}: {col['type']} {nullable}{pk_marker}"
                )

            # Foreign keys
            if table_info["foreign_keys"]:
                context_parts.append("Foreign Keys:")
                for fk in table_info["foreign_keys"]:
                    context_parts.append(
                        f"  - {', '.join(fk['constrained_columns'])} -> "
                        f"{fk['referred_table']}({', '.join(fk['referred_columns'])})"
                    )

            # Indexes
            if table_info["indexes"]:
                context_parts.append("Indexes:")
                for idx in table_info["indexes"]:
                    unique = "UNIQUE " if idx["unique"] else ""
                    context_parts.append(
                        f"  - {idx['name']}: {unique}({', '.join(idx['columns'])})"
                    )

        return "\n".join(context_parts)

    def get_schema_json(self, specific_tables: List[str] = None) -> str:
        """Get schema as JSON string

        Args:
            specific_tables: Optional list of table names to get schema for.
                           If None, gets schema for all tables.
        """
        return json.dumps(self.get_full_schema(specific_tables), indent=2)

    def save_schema_to_file(self, file_path: str, specific_tables: List[str] = None) -> str:
        """Save database schema to a JSON file

        Args:
            file_path: Path where to save the schema file
            specific_tables: Optional list of table names to save schema for.
                           If None, saves schema for all tables.

        Returns:
            str: Absolute path to the saved schema file
        """
        schema = self.get_full_schema(specific_tables)

        # Add metadata
        schema["metadata"] = {
            "exported_at": datetime.utcnow().isoformat(),
            "database_url": self.database_url,
            "total_tables": schema["total_tables"]
        }

        # Ensure directory exists
        os.makedirs(os.path.dirname(file_path) if os.path.dirname(file_path) else ".", exist_ok=True)

        # Write to file
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(schema, f, indent=2, ensure_ascii=False)

        # Cache the schema
        self.cached_schema = schema
        self.schema_file = file_path

        return os.path.abspath(file_path)

    def load_schema_from_file(self, file_path: Optional[str] = None) -> Dict[str, Any]:
        """Load database schema from a JSON file

        Args:
            file_path: Path to the schema file. If None, uses self.schema_file

        Returns:
            Dict containing the schema information

        Raises:
            FileNotFoundError: If the schema file doesn't exist
            json.JSONDecodeError: If the file is not valid JSON
        """
        path = file_path or self.schema_file

        if not path:
            raise ValueError("No schema file path provided")

        if not os.path.exists(path):
            raise FileNotFoundError(f"Schema file not found: {path}")

        with open(path, 'r', encoding='utf-8') as f:
            schema = json.load(f)

        # Cache the schema
        self.cached_schema = schema
        self.schema_file = path

        return schema

    def get_schema_from_file_or_db(self, specific_tables: List[str] = None) -> Dict[str, Any]:
        """Get schema from file if available, otherwise from database

        Args:
            specific_tables: Optional list of table names to get schema for.
                           If None, gets schema for all tables.

        Returns:
            Dict containing the schema information
        """
        # Try to load from file first
        if self.schema_file and os.path.exists(self.schema_file):
            try:
                schema = self.load_schema_from_file()

                # If specific tables requested, filter the schema
                if specific_tables:
                    filtered_tables = {k: v for k, v in schema["tables"].items() if k in specific_tables}
                    schema["tables"] = filtered_tables
                    schema["total_tables"] = len(filtered_tables)

                return schema
            except Exception as e:
                print(f"Warning: Could not load schema from file: {e}")
                print("Falling back to database connection...")

        # Fall back to database
        return self.get_full_schema(specific_tables)

    def generate_schema_context_from_file(
        self,
        file_path: Optional[str] = None,
        specific_tables: List[str] = None,
        question: str = None,
        use_smart_selection: bool = True,
        max_tables: int = 10
    ) -> str:
        """Generate schema context string from a file

        Args:
            file_path: Path to the schema file. If None, uses self.schema_file
            specific_tables: Optional list of table names to generate schema for.
                           If None, generates schema for all tables.
            question: Optional question to intelligently select relevant tables
            use_smart_selection: Whether to use smart table selection based on question
            max_tables: Maximum number of tables to include when using smart selection

        Returns:
            Formatted schema context string for LLM prompts
        """
        schema = self.load_schema_from_file(file_path)

        context_parts = ["Database Schema:\n"]

        # Smart table selection if question is provided and no specific tables
        if question and not specific_tables and use_smart_selection:
            all_tables = list(schema["tables"].keys())
            selector = SmartSchemaSelector(all_tables)
            specific_tables = selector.select_relevant_tables(question, max_tables)
            print(f"Smart selection from file: {len(specific_tables)} tables from {len(all_tables)} total")
            print(f"Selected: {', '.join(specific_tables)}")

        # Filter tables if specific ones requested
        tables_to_include = schema["tables"]
        if specific_tables:
            tables_to_include = {k: v for k, v in schema["tables"].items() if k in specific_tables}
            context_parts.append(f"Relevant tables: {', '.join(specific_tables)}")
            context_parts.append(f"Tables shown: {len(tables_to_include)}\n")

        # Add metadata if available
        if "metadata" in schema:
            metadata = schema["metadata"]
            context_parts.append(f"Schema exported at: {metadata.get('exported_at', 'unknown')}\n")

        for table_name, table_info in tables_to_include.items():
            context_parts.append(f"\nTable: {table_name}")

            # Columns
            context_parts.append("Columns:")
            for col in table_info["columns"]:
                pk_marker = " (PRIMARY KEY)" if col["name"] in table_info["primary_keys"] else ""
                nullable = "NULL" if col["nullable"] else "NOT NULL"
                context_parts.append(
                    f"  - {col['name']}: {col['type']} {nullable}{pk_marker}"
                )

            # Foreign keys
            if table_info["foreign_keys"]:
                context_parts.append("Foreign Keys:")
                for fk in table_info["foreign_keys"]:
                    context_parts.append(
                        f"  - {', '.join(fk['constrained_columns'])} -> "
                        f"{fk['referred_table']}({', '.join(fk['referred_columns'])})"
                    )

            # Indexes
            if table_info["indexes"]:
                context_parts.append("Indexes:")
                for idx in table_info["indexes"]:
                    unique = "UNIQUE " if idx["unique"] else ""
                    context_parts.append(
                        f"  - {idx['name']}: {unique}({', '.join(idx['columns'])})"
                    )

        return "\n".join(context_parts)
