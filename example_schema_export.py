"""
Example script demonstrating schema export and usage
This shows how to export a database schema to a file and use it for SQL generation
"""

import requests
import json
from typing import Dict, Any

# API base URL
BASE_URL = "http://localhost:8000/api/v1"


def print_json(data: Dict[Any, Any]) -> None:
    """Pretty print JSON data"""
    print(json.dumps(data, indent=2))


def export_schema_example():
    """Example 1: Export database schema to a file"""
    print("\n" + "="*60)
    print("Example 1: Export Database Schema to File")
    print("="*60)

    # Export entire schema
    response = requests.post(
        f"{BASE_URL}/schema/export",
        json={
            "database_url": "sqlite:///./example.db",  # Optional, uses default if not provided
            "file_name": "my_database_schema"  # Optional, generates timestamp-based name if not provided
        }
    )

    if response.status_code == 200:
        data = response.json()
        print("\nSchema exported successfully!")
        print(f"File path: {data['file_path']}")
        print(f"Total tables: {data['total_tables']}")
        print(f"Exported at: {data['exported_at']}")
        return data['file_path']
    else:
        print(f"Error: {response.status_code}")
        print(response.json())
        return None


def export_specific_tables():
    """Example 2: Export schema for specific tables only"""
    print("\n" + "="*60)
    print("Example 2: Export Schema for Specific Tables")
    print("="*60)

    # Export only specific tables
    response = requests.post(
        f"{BASE_URL}/schema/export",
        json={
            "tables": ["users", "orders", "products"],  # Only export these tables
            "file_name": "partial_schema"
        }
    )

    if response.status_code == 200:
        data = response.json()
        print("\nPartial schema exported successfully!")
        print(f"File path: {data['file_path']}")
        print(f"Total tables: {data['total_tables']}")
        return data['file_path']
    else:
        print(f"Error: {response.status_code}")
        print(response.json())
        return None


def generate_sql_with_schema_file(schema_file_path: str):
    """Example 3: Generate SQL using schema file instead of database connection"""
    print("\n" + "="*60)
    print("Example 3: Generate SQL Using Schema File")
    print("="*60)

    # Questions to convert to SQL
    questions = [
        "Show all users who registered in the last 30 days",
        "Get the top 10 products by sales",
        "Find customers with more than 5 orders"
    ]

    for i, question in enumerate(questions, 1):
        print(f"\n--- Query {i} ---")
        print(f"Question: {question}")

        response = requests.post(
            f"{BASE_URL}/generate-sql",
            json={
                "question": question,
                "schema_file": schema_file_path,  # Use schema file instead of connecting to DB
                "use_context": True,
                "max_context_results": 3
            }
        )

        if response.status_code == 200:
            data = response.json()
            print(f"SQL: {data['sql_query']}")
            print(f"Execution Time: {data['execution_time']:.3f}s")
        else:
            print(f"Error: {response.status_code}")
            print(response.json())


def compare_performance():
    """Example 4: Compare performance - with and without schema file"""
    print("\n" + "="*60)
    print("Example 4: Performance Comparison")
    print("="*60)

    question = "Show all active users with their order count"

    # First, generate SQL without schema file (connects to DB)
    print("\nMethod 1: Using database connection")
    response1 = requests.post(
        f"{BASE_URL}/generate-sql",
        json={
            "question": question,
            "use_context": False
        }
    )

    if response1.status_code == 200:
        data1 = response1.json()
        print(f"Execution Time: {data1['execution_time']:.3f}s")

    # Then, generate SQL with schema file (no DB connection needed)
    print("\nMethod 2: Using schema file")

    # First export the schema
    export_response = requests.post(
        f"{BASE_URL}/schema/export",
        json={"file_name": "performance_test_schema"}
    )

    if export_response.status_code == 200:
        schema_file = export_response.json()['file_path']

        response2 = requests.post(
            f"{BASE_URL}/generate-sql",
            json={
                "question": question,
                "schema_file": schema_file,
                "use_context": False
            }
        )

        if response2.status_code == 200:
            data2 = response2.json()
            print(f"Execution Time: {data2['execution_time']:.3f}s")

            if response1.status_code == 200:
                speedup = data1['execution_time'] / data2['execution_time']
                print(f"\nSpeedup: {speedup:.2f}x faster with schema file")


def view_exported_schema():
    """Example 5: View the contents of exported schema file"""
    print("\n" + "="*60)
    print("Example 5: View Exported Schema File")
    print("="*60)

    # Export schema first
    response = requests.post(
        f"{BASE_URL}/schema/export",
        json={"file_name": "view_example_schema"}
    )

    if response.status_code == 200:
        data = response.json()
        file_path = data['file_path']

        print(f"\nSchema file created at: {file_path}")
        print("\nSchema file structure:")
        print("- metadata: export timestamp, database info")
        print("- tables: dictionary of all tables")
        print("  - columns: column definitions with types")
        print("  - primary_keys: list of primary key columns")
        print("  - foreign_keys: foreign key relationships")
        print("  - indexes: database indexes")

        print("\nYou can:")
        print("1. Version control this file")
        print("2. Share it with team members")
        print("3. Use it for SQL generation without DB access")
        print("4. Update it when schema changes")


def main():
    """Run all examples"""
    print("="*60)
    print("Schema Export Feature - Examples")
    print("="*60)
    print("\nMake sure the API server is running on http://localhost:8000")
    print("Start it with: python -m app.main\n")

    try:
        # Run examples
        schema_file = export_schema_example()

        if schema_file:
            export_specific_tables()
            generate_sql_with_schema_file(schema_file)
            # compare_performance()  # Uncomment to run performance comparison
            view_exported_schema()

        print("\n" + "="*60)
        print("Examples completed successfully!")
        print("="*60)
        print("\nBenefits of using schema files:")
        print("1. Faster SQL generation (no DB connection overhead)")
        print("2. Works offline or without DB credentials")
        print("3. Schema versioning and documentation")
        print("4. Consistent schema across environments")
        print("5. Reduced database load")

    except requests.exceptions.ConnectionError:
        print("\nError: Could not connect to the API server")
        print("Make sure the server is running: python -m app.main")
    except Exception as e:
        print(f"\nError: {e}")


if __name__ == "__main__":
    main()
