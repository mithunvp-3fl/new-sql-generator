"""
Test script to validate the enhanced Vega-Lite few-shot prompt improvements
"""
import sys
import requests
import json
from typing import Dict, Any

# Configuration
BASE_URL = "http://localhost:8000"

def test_vega_generation():
    """Test various question types to see if Vega specs are generated correctly"""
    
    test_cases = [
        {
            "name": "Time Series",
            "question": "Show monthly inspection schedules for 2025",
            "expected_chart": "line",
            "expected_fields": ["month", "count"]
        },
        {
            "name": "Top N Rankings", 
            "question": "Get top 10 defects by count",
            "expected_chart": "bar",
            "expected_orientation": "horizontal"
        },
        {
            "name": "Distribution",
            "question": "Show schedule type distribution",
            "expected_chart": "arc",
            "expected_fields": ["type", "count"]
        },
        {
            "name": "Comparison",
            "question": "Compare schedules by vendor",
            "expected_chart": "bar",
            "expected_orientation": "vertical"
        },
        {
            "name": "Single Value (should be null)",
            "question": "What is the total number of schedules?",
            "expected_chart": None
        }
    ]
    
    print("=" * 80)
    print("TESTING ENHANCED VEGA-LITE GENERATION")
    print("=" * 80)
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n--- Test {i}: {test_case['name']} ---")
        print(f"Question: {test_case['question']}")
        
        try:
            response = requests.post(
                f"{BASE_URL}/generate-sql",
                json={"question": test_case['question']},
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                
                print(f"✓ SQL Generated: {data['sql_query'][:100]}...")
                print(f"✓ Execution Time: {data['execution_time']:.3f}s")
                
                vega_spec = data.get('vega_lite_spec')
                if vega_spec:
                    print("✓ Vega-Lite Spec Generated:")
                    print(f"  - Schema: {vega_spec.get('$schema', 'Missing')}")
                    print(f"  - Mark: {vega_spec.get('mark', 'Missing')}")
                    print(f"  - Title: {vega_spec.get('title', 'Missing')}")
                    
                    # Check encoding
                    encoding = vega_spec.get('encoding', {})
                    print(f"  - Encoding axes: {list(encoding.keys())}")
                    
                    # Validate field names
                    for axis, config in encoding.items():
                        if 'field' in config:
                            print(f"    {axis}: {config['field']} ({config.get('type', 'no type')})")
                    
                    # Check for labelAngle
                    x_encoding = encoding.get('x', {})
                    if 'axis' in x_encoding and 'labelAngle' in x_encoding['axis']:
                        print(f"  - X-axis labelAngle: {x_encoding['axis']['labelAngle']}")
                    
                    # Validate against expectations
                    mark = vega_spec.get('mark')
                    if isinstance(mark, dict):
                        mark_type = mark.get('type')
                    else:
                        mark_type = mark
                    
                    expected_chart = test_case.get('expected_chart')
                    if expected_chart:
                        if mark_type == expected_chart:
                            print(f"  ✓ Correct chart type: {mark_type}")
                        else:
                            print(f"  ⚠ Expected {expected_chart}, got {mark_type}")
                    
                else:
                    if test_case['expected_chart'] is None:
                        print("✓ Correctly returned null for single value query")
                    else:
                        print("⚠ No Vega-Lite spec generated (unexpected)")
                
            else:
                print(f"✗ Error: {response.status_code}")
                print(f"  Response: {response.text}")
                
        except requests.exceptions.ConnectionError:
            print("✗ Error: Could not connect to API server")
            print("  Make sure the server is running: python -m app.main")
            break
        except Exception as e:
            print(f"✗ Error: {e}")

def test_multi_question_vega():
    """Test multi-question endpoint with Vega generation"""
    
    print("\n" + "=" * 80)
    print("TESTING MULTI-QUESTION VEGA GENERATION")
    print("=" * 80)
    
    multi_question = """
    first row show top 5 defects by count,
    second row show monthly schedule trends for 2025,
    third row show schedule type distribution,
    fourth row get total number of schedules
    """
    
    try:
        response = requests.post(
            f"{BASE_URL}/multi-question",
            json={"questions": multi_question.strip()},
            timeout=60
        )
        
        if response.status_code == 200:
            data = response.json()
            
            print(f"✓ Generated {len(data.get('results', {}))} queries")
            
            # Check metadata for Vega specs
            metadata = data.get('metadata', {})
            for row_id, meta in metadata.items():
                print(f"\n--- {row_id} ---")
                print(f"SQL: {meta.get('sql_query', 'Missing')[:80]}...")
                print(f"Rows: {meta.get('row_count', 0)}")
                
                vega_spec = meta.get('vega_lite_spec')
                if vega_spec:
                    mark = vega_spec.get('mark')
                    if isinstance(mark, dict):
                        mark_type = mark.get('type')
                    else:
                        mark_type = mark
                    print(f"✓ Vega Chart: {mark_type} - '{vega_spec.get('title', 'No title')}'")
                else:
                    print("- No Vega spec (expected for single values)")
        else:
            print(f"✗ Error: {response.status_code}")
            print(f"  Response: {response.text}")
            
    except Exception as e:
        print(f"✗ Error: {e}")

def validate_vega_spec_structure(spec: Dict[str, Any]) -> bool:
    """Validate that a Vega-Lite spec has the required structure"""
    required_fields = ['$schema', 'mark', 'encoding']
    
    for field in required_fields:
        if field not in spec:
            print(f"Missing required field: {field}")
            return False
    
    # Check encoding has at least one axis
    encoding = spec.get('encoding', {})
    if not encoding:
        print("Encoding is empty")
        return False
    
    # Check for field names in encoding
    for axis, config in encoding.items():
        if 'field' in config:
            field_name = config['field']
            if not field_name or not isinstance(field_name, str):
                print(f"Invalid field name in {axis}: {field_name}")
                return False
    
    return True

if __name__ == "__main__":
    print("Testing Enhanced Vega-Lite Generation")
    print("Make sure the API server is running on http://localhost:8000")
    print("Start it with: python -m app.main\n")
    
    # Test individual questions
    test_vega_generation()
    
    # Test multi-question endpoint
    test_multi_question_vega()
    
    print("\n" + "=" * 80)
    print("TESTING COMPLETED")
    print("=" * 80)
    print("\nKey improvements to look for:")
    print("1. More consistent chart type selection based on question patterns")
    print("2. Better field name matching between SQL and Vega specs")
    print("3. Proper validation of generated specs")
    print("4. Appropriate null returns for single-value queries")
    print("5. Horizontal labels (labelAngle: 0) for better readability")
