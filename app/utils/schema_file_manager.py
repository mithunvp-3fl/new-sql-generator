"""
Schema File Manager - Handles multiple schema files with pattern matching
"""

import os
import json
import glob
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class SchemaFileManager:
    """Manages multiple schema files with glob pattern support"""

    def __init__(self, schema_patterns: str):
        """
        Initialize schema file manager

        Args:
            schema_patterns: Comma-separated list of file paths or glob patterns
                Examples:
                - "./schemas/database_schema.json"
                - "./schemas/*.json"
                - "./schemas/prod_*.json,./schemas/staging_*.json"
        """
        self.schema_patterns = [p.strip() for p in schema_patterns.split(',')]
        self.loaded_schemas: List[Dict[str, Any]] = []

    def load_schemas(self) -> List[Dict[str, Any]]:
        """
        Load all schema files matching the patterns

        Returns:
            List of schema dictionaries
        """
        self.loaded_schemas = []
        all_files = []

        # Expand glob patterns
        for pattern in self.schema_patterns:
            # Handle glob patterns
            if '*' in pattern or '?' in pattern:
                matching_files = glob.glob(pattern)
                all_files.extend(matching_files)
                logger.info(f"Pattern '{pattern}' matched {len(matching_files)} files")
            else:
                # Direct file path
                if os.path.exists(pattern):
                    all_files.append(pattern)
                else:
                    logger.warning(f"Schema file not found: {pattern}")

        # Load each file
        for file_path in all_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    schema = json.load(f)
                    schema['_source_file'] = file_path  # Track source
                    self.loaded_schemas.append(schema)
                    logger.info(f"Loaded schema from: {file_path}")
            except Exception as e:
                logger.error(f"Failed to load schema from {file_path}: {e}")

        logger.info(f"Total schemas loaded: {len(self.loaded_schemas)}")
        return self.loaded_schemas

    def merge_schemas(self) -> Dict[str, Any]:
        """
        Merge all loaded schemas into a single schema

        Returns:
            Merged schema dictionary
        """
        if not self.loaded_schemas:
            raise ValueError("No schemas loaded")

        # Initialize merged schema
        merged = {
            "tables": {},
            "total_tables": 0,
            "metadata": {
                "source_files": [],
                "merged_at": None
            }
        }

        # Merge all schemas
        for schema in self.loaded_schemas:
            source_file = schema.get('_source_file', 'unknown')
            merged["metadata"]["source_files"].append(source_file)

            # Merge tables
            if "tables" in schema:
                for table_name, table_info in schema["tables"].items():
                    if table_name in merged["tables"]:
                        logger.warning(f"Duplicate table '{table_name}' found in {source_file}, skipping")
                    else:
                        merged["tables"][table_name] = table_info

        merged["total_tables"] = len(merged["tables"])

        # Update metadata
        from datetime import datetime
        merged["metadata"]["merged_at"] = datetime.utcnow().isoformat()

        logger.info(f"Merged {len(self.loaded_schemas)} schemas into {merged['total_tables']} tables")
        return merged

    def get_combined_schema_context(
        self,
        question: Optional[str] = None,
        use_smart_selection: bool = True,
        max_tables: int = 10
    ) -> str:
        """
        Get combined schema context from all loaded schemas

        Args:
            question: Natural language question (for smart selection)
            use_smart_selection: Whether to use smart table selection
            max_tables: Maximum tables to include

        Returns:
            Formatted schema context string
        """
        merged_schema = self.merge_schemas()

        # If smart selection is enabled and question provided
        if question and use_smart_selection:
            from app.utils.smart_schema_selector import SmartSchemaSelector

            table_names = list(merged_schema["tables"].keys())
            selector = SmartSchemaSelector(table_names)
            selected_tables = selector.select_relevant_tables(question, max_tables)

            logger.info(f"Smart selection: {len(selected_tables)} tables from {len(table_names)} total")
        else:
            selected_tables = list(merged_schema["tables"].keys())

        # Format schema context
        schema_lines = []
        schema_lines.append("DATABASE SCHEMA:\n")

        for table_name in selected_tables:
            if table_name not in merged_schema["tables"]:
                continue

            table_info = merged_schema["tables"][table_name]
            schema_lines.append(f"\nTable: {table_name}")

            # Add columns
            if "columns" in table_info:
                for col in table_info["columns"]:
                    col_name = col.get("name", "")
                    col_type = col.get("type", "")
                    nullable = "NULL" if col.get("nullable", True) else "NOT NULL"
                    schema_lines.append(f"  - {col_name} ({col_type}) {nullable}")

            # Add foreign keys
            if "foreign_keys" in table_info and table_info["foreign_keys"]:
                schema_lines.append("  Foreign Keys:")
                for fk in table_info["foreign_keys"]:
                    schema_lines.append(f"    - {fk}")

            # Add indexes
            if "indexes" in table_info and table_info["indexes"]:
                schema_lines.append("  Indexes:")
                for idx in table_info["indexes"]:
                    schema_lines.append(f"    - {idx}")

        return "\n".join(schema_lines)

    def get_table_count(self) -> int:
        """Get total number of tables across all schemas"""
        merged = self.merge_schemas()
        return merged["total_tables"]

    def get_source_files(self) -> List[str]:
        """Get list of source files"""
        return [s.get('_source_file', 'unknown') for s in self.loaded_schemas]


def load_schema_from_patterns(
    schema_patterns: str,
    question: Optional[str] = None,
    use_smart_selection: bool = True,
    max_tables: int = 10
) -> str:
    """
    Convenience function to load and merge schemas from patterns

    Args:
        schema_patterns: Comma-separated patterns
        question: Natural language question
        use_smart_selection: Enable smart table selection
        max_tables: Max tables to include

    Returns:
        Formatted schema context string
    """
    manager = SchemaFileManager(schema_patterns)
    manager.load_schemas()
    return manager.get_combined_schema_context(question, use_smart_selection, max_tables)
