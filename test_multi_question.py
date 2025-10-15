"""
Test script for the multi-question endpoint

This script demonstrates how to use the new /multi-question endpoint to process
multiple questions in a single request and get results grouped by row ID.
"""

import requests
import json

# API base URL
BASE_URL = "http://localhost:8000"

def test_multi_question_string_format():
    """
    Test multi-question endpoint using natural language format with embedded row numbers
    """
    print("=" * 80)
    print("TEST 1: Multi-question with embedded row numbers (natural language)")
    print("=" * 80)

    # Example: Multiple questions with row identifiers embedded in text
    # Note: Questions can contain commas!
    payload = {
        "questions": "first row show me all products with name, price, and status, second row count total orders, third row get top 5 customers by revenue"
    }

    print("\nRequest payload:")
    print(json.dumps(payload, indent=2))

    response = requests.post(f"{BASE_URL}/multi-question", json=payload)

    print(f"\nResponse status: {response.status_code}")

    if response.status_code == 200:
        result = response.json()

        print("\nResults:")
        for row_id, row_array in result['execution_details'].items():
            details = row_array[0]  # Get the single object from the array
            sql = details['sql_queries'][row_id]

            print(f"\n{row_id}:")
            print(f"  - Row count: {details['row_count']}")
            print(f"  - SQL: {sql[:100]}...")
            print(f"  - Execution time: {details['execution_time']:.3f}s")
            print(f"  - Success: {details['execution_success']}")
    else:
        print(f"Error: {response.text}")


def test_multi_question_list_format():
    """
    Test multi-question endpoint using numeric format (1st, 2nd, 3rd)
    """
    print("\n" + "=" * 80)
    print("TEST 2: Multi-question with numeric ordinals (1st row, 2nd row, 3rd row)")
    print("=" * 80)

    # Example: Using 1st, 2nd, 3rd format
    payload = {
        "questions": "1st row show all active schedules with id, name, status, 2nd row count defects by status, category, 3rd row get monthly audit summary for 2025"
    }

    print("\nRequest payload:")
    print(json.dumps(payload, indent=2))

    response = requests.post(f"{BASE_URL}/multi-question", json=payload)

    print(f"\nResponse status: {response.status_code}")

    if response.status_code == 200:
        result = response.json()

        print("\nDetailed results:")
        for row_id in sorted(result['execution_details'].keys()):
            row_array = result['execution_details'][row_id]
            details = row_array[0]  # Get the single object from the array
            sql = details['sql_queries'][row_id]

            print(f"\n{row_id}:")
            print(f"  Generated SQL: {sql}")
            print(f"  Row count: {details['row_count']}")
            print(f"  Execution time: {details['execution_time']:.3f}s")
            print(f"  Columns: {details['columns']}")
            print(f"  Has Vega-Lite spec: {'Yes' if details.get('vega_lite_spec') else 'No'}")

            # Show vega spec summary if present
            if details.get('vega_lite_spec'):
                vega = details['vega_lite_spec']
                print(f"  Vega spec: {vega.get('mark', 'N/A')} chart with title '{vega.get('title', 'N/A')}'")
    else:
        print(f"Error: {response.text}")


def test_output_format():
    """
    Demonstrate the exact output format that matches user requirements:
    {"row1": [{}, {}], "row2": [{}, {}]}
    """
    print("\n" + "=" * 80)
    print("TEST 3: Verify output format with commas in questions")
    print("=" * 80)

    # This demonstrates that questions can contain commas naturally
    payload = {
        "questions": "first row show schedules with id, name, status, and date, second row count total schedules by status, type, category"
    }

    print("\nRequest payload:")
    print(json.dumps(payload, indent=2))

    response = requests.post(f"{BASE_URL}/multi-question", json=payload)

    if response.status_code == 200:
        result = response.json()

        print("\nExecution details (new format):")
        print(json.dumps(result['execution_details'], indent=2))

        print("\n\nComplete response structure:")
        print(json.dumps(result, indent=2))
    else:
        print(f"Error: {response.text}")


if __name__ == "__main__":
    print("Multi-Question Endpoint Test Suite")
    print("=" * 80)
    print("\nThis test demonstrates the new /multi-question endpoint")
    print("that processes multiple questions and returns results in the format:")
    print('{"execution_details": {"row1": [{...}], "row2": [{...}]}}')
    print("\nNote: Check the API server console to see detailed logging including:")
    print("  - Number of questions parsed")
    print("  - LLM response time for each question")
    print("  - Generated SQL for each row")
    print("  - Final summary with success/failure counts")
    print("\n")

    try:
        # Test 1: String format
        test_multi_question_string_format()

        # Test 2: List format
        test_multi_question_list_format()

        # Test 3: Verify output format
        test_output_format()

        print("\n" + "=" * 80)
        print("All tests completed!")
        print("=" * 80)

    except requests.exceptions.ConnectionError:
        print("\nERROR: Could not connect to the API server.")
        print("Make sure the server is running with: uvicorn app.main:app --reload")
    except Exception as e:
        print(f"\nERROR: {str(e)}")
