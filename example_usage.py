"""
Example usage script for the Text-to-SQL Generator API
"""

import requests
import json
from typing import Dict, Any

# API base URL
BASE_URL = "http://localhost:8000/api/v1"


def print_json(data: Dict[Any, Any]) -> None:
    """Pretty print JSON data"""
    print(json.dumps(data, indent=2))


def check_health() -> None:
    """Check API health"""
    print("\n" + "="*60)
    print("1. Checking API Health")
    print("="*60)

    response = requests.get(f"{BASE_URL}/health")
    print_json(response.json())


def get_database_schema() -> None:
    """Get database schema"""
    print("\n" + "="*60)
    print("2. Getting Database Schema")
    print("="*60)

    # Example with SQLite (you can change to your database URL)
    response = requests.post(
        f"{BASE_URL}/schema",
        json={
            "database_url": "sqlite:///./example.db"
        }
    )

    if response.status_code == 200:
        data = response.json()
        print("\nSchema Text:")
        print(data["schema_text"])
    else:
        print(f"Error: {response.status_code}")
        print(response.json())


def generate_sql_queries() -> None:
    """Generate SQL queries from natural language"""
    print("\n" + "="*60)
    print("3. Generating SQL Queries (Minimal Request)")
    print("="*60)

    # Example questions - just send the question, everything else is automatic!
    questions = [
        "Show all users who registered in the last 30 days",
        "Count the total number of orders",
        "Find the top 10 customers by total purchase amount",
        "Get all products that are out of stock",
        "Show users who have never placed an order",
    ]

    for i, question in enumerate(questions, 1):
        print(f"\n--- Query {i} ---")
        print(f"Question: {question}")

        # Minimal request - just the question!
        # Schema is loaded from local file automatically
        # Similar queries are searched automatically
        response = requests.post(
            f"{BASE_URL}/generate-sql",
            json={
                "question": question
                # That's it! All other fields are optional with smart defaults
            }
        )

        if response.status_code == 200:
            data = response.json()
            print(f"SQL: {data['sql_query']}")
            print(f"Execution Time: {data['execution_time']:.3f}s")

            if data.get('similar_queries'):
                print(f"Similar queries found: {len(data['similar_queries'])}")
                for sq in data['similar_queries']:
                    print(f"  - {sq['question']} (similarity: {sq['similarity']:.2f})")
        else:
            print(f"Error: {response.status_code}")
            print(response.json())


def find_similar_queries() -> None:
    """Find similar queries"""
    print("\n" + "="*60)
    print("4. Finding Similar Queries")
    print("="*60)

    response = requests.post(
        f"{BASE_URL}/similar-queries",
        json={
            "question": "Show me active users",
            "limit": 5
        }
    )

    if response.status_code == 200:
        data = response.json()
        print(f"Question: {data['question']}")
        print(f"Found {data['count']} similar queries:")

        for sq in data['similar_queries']:
            print(f"\n  Question: {sq['question']}")
            print(f"  SQL: {sq['sql_query']}")
            print(f"  Similarity: {sq['similarity']:.2f}")
    else:
        print(f"Error: {response.status_code}")


def get_query_history() -> None:
    """Get query history"""
    print("\n" + "="*60)
    print("5. Getting Query History")
    print("="*60)

    response = requests.get(f"{BASE_URL}/history?limit=5")

    if response.status_code == 200:
        queries = response.json()
        print(f"Retrieved {len(queries)} recent queries:\n")

        for q in queries:
            print(f"ID: {q['id']}")
            print(f"Question: {q['question']}")
            print(f"SQL: {q['sql_query']}")
            print(f"Success: {'✓' if q['success'] == 1 else '✗'}")
            print(f"Created: {q['created_at']}")
            print("-" * 40)
    else:
        print(f"Error: {response.status_code}")


def get_statistics() -> None:
    """Get system statistics"""
    print("\n" + "="*60)
    print("6. Getting System Statistics")
    print("="*60)

    response = requests.get(f"{BASE_URL}/stats")

    if response.status_code == 200:
        print_json(response.json())
    else:
        print(f"Error: {response.status_code}")


def advanced_example() -> None:
    """Advanced example with complex query"""
    print("\n" + "="*60)
    print("7. Advanced Example (Still Just The Question!)")
    print("="*60)

    # Complex question
    question = """
    Show me a report of monthly revenue for the last 6 months,
    including the number of orders and average order value,
    grouped by month and sorted by date
    """

    print(f"Question: {question.strip()}")

    # Even complex queries - just send the question!
    response = requests.post(
        f"{BASE_URL}/generate-sql",
        json={
            "question": question.strip()
        }
    )

    if response.status_code == 200:
        data = response.json()
        print(f"\nGenerated SQL:\n{data['sql_query']}")
        print(f"\nExecution Time: {data['execution_time']:.3f}s")
    else:
        print(f"Error: {response.status_code}")
        print(response.json())


def main():
    """Run all examples"""
    print("="*60)
    print("Text-to-SQL Generator - Example Usage")
    print("="*60)
    print("\nMake sure the API server is running on http://localhost:8000")
    print("Start it with: python -m app.main")

    try:
        # Run examples
        check_health()
        # get_database_schema()  # Uncomment if you have a database set up
        generate_sql_queries()
        # find_similar_queries()  # Uncomment after generating some queries
        get_query_history()
        get_statistics()
        advanced_example()

        print("\n" + "="*60)
        print("Examples completed successfully!")
        print("="*60)

    except requests.exceptions.ConnectionError:
        print("\n❌ Error: Could not connect to the API server")
        print("Make sure the server is running: python -m app.main")
    except Exception as e:
        print(f"\n❌ Error: {e}")


if __name__ == "__main__":
    main()
