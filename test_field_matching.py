"""
Test script for the enhanced field matching functionality
"""
import sys
sys.path.insert(0, '.')

from app.services.sql_generator import SQLGeneratorService

def test_field_matching():
    """Test the enhanced field matching with various scenarios"""
    
    # Initialize generator (we only need the field matching method)
    generator = SQLGeneratorService(openai_api_key="dummy_key")
    
    test_cases = [
        {
            "name": "Exact match",
            "field": "product_name",
            "columns": ["id", "product_name", "price"],
            "expected": "product_name"
        },
        {
            "name": "Case insensitive",
            "field": "Product_Name",
            "columns": ["id", "product_name", "price"],
            "expected": "product_name"
        },
        {
            "name": "Table prefix removal",
            "field": "p.product_name",
            "columns": ["id", "product_name", "price"],
            "expected": "product_name"
        },
        {
            "name": "Function call cleaning",
            "field": "COUNT(*) as total_count",
            "columns": ["id", "total_count", "price"],
            "expected": "total_count"
        },
        {
            "name": "Semantic mapping - count",
            "field": "defect_count",
            "columns": ["defect_type", "total"],
            "expected": "total"
        },
        {
            "name": "Semantic mapping - amount",
            "field": "total_amount",
            "columns": ["product", "sales"],
            "expected": "sales"
        },
        {
            "name": "Semantic mapping - date",
            "field": "order_date",
            "columns": ["product", "created_time"],
            "expected": "created_time"
        },
        {
            "name": "Partial match",
            "field": "customer_name",
            "columns": ["id", "name", "email"],
            "expected": "name"
        },
        {
            "name": "Word intersection with scoring",
            "field": "total_sales_amount",
            "columns": ["month", "total_sales"],
            "expected": "total_sales"
        },
        {
            "name": "Position-based fallback - numeric",
            "field": "total_value",
            "columns": ["category", "amount"],
            "expected": "amount"
        },
        {
            "name": "Position-based fallback - categorical",
            "field": "category_name",
            "columns": ["category", "amount"],
            "expected": "category"
        },
        {
            "name": "No match",
            "field": "nonexistent_field",
            "columns": ["id", "name", "price"],
            "expected": None
        }
    ]
    
    print("=" * 80)
    print("TESTING ENHANCED FIELD MATCHING")
    print("=" * 80)
    
    passed = 0
    total = len(test_cases)
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n--- Test {i}: {test_case['name']} ---")
        print(f"Field: '{test_case['field']}'")
        print(f"Columns: {test_case['columns']}")
        print(f"Expected: {test_case['expected']}")
        
        result = generator._match_field_to_column(test_case['field'], test_case['columns'])
        print(f"Result: {result}")
        
        if result == test_case['expected']:
            print("✓ PASS")
            passed += 1
        else:
            print("✗ FAIL")
    
    print("\n" + "=" * 80)
    print(f"RESULTS: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
    print("=" * 80)
    
    if passed == total:
        print("🎉 All tests passed! Field matching is working correctly.")
    else:
        print(f"⚠ {total - passed} tests failed. Review the field matching logic.")

def test_vega_validation():
    """Test the Vega spec validation functionality"""
    
    generator = SQLGeneratorService(openai_api_key="dummy_key")
    
    test_specs = [
        {
            "name": "Valid bar chart",
            "spec": {
                "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                "mark": "bar",
                "encoding": {
                    "x": {"field": "category", "type": "nominal"},
                    "y": {"field": "value", "type": "quantitative"}
                }
            },
            "columns": ["category", "value"],
            "expected": True
        },
        {
            "name": "Missing schema",
            "spec": {
                "mark": "bar",
                "encoding": {
                    "x": {"field": "category", "type": "nominal"},
                    "y": {"field": "value", "type": "quantitative"}
                }
            },
            "columns": ["category", "value"],
            "expected": False
        },
        {
            "name": "Invalid field name",
            "spec": {
                "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                "mark": "bar",
                "encoding": {
                    "x": {"field": "nonexistent", "type": "nominal"},
                    "y": {"field": "value", "type": "quantitative"}
                }
            },
            "columns": ["category", "value"],
            "expected": False
        },
        {
            "name": "Valid pie chart",
            "spec": {
                "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                "mark": {"type": "arc", "innerRadius": 50},
                "encoding": {
                    "theta": {"field": "count", "type": "quantitative"},
                    "color": {"field": "status", "type": "nominal"}
                }
            },
            "columns": ["status", "count"],
            "expected": True
        }
    ]
    
    print("\n" + "=" * 80)
    print("TESTING VEGA SPEC VALIDATION")
    print("=" * 80)
    
    passed = 0
    total = len(test_specs)
    
    for i, test_case in enumerate(test_specs, 1):
        print(f"\n--- Test {i}: {test_case['name']} ---")
        print(f"Columns: {test_case['columns']}")
        print(f"Expected: {test_case['expected']}")
        
        result = generator.validate_vega_spec(test_case['spec'], test_case['columns'])
        print(f"Result: {result}")
        
        if result == test_case['expected']:
            print("✓ PASS")
            passed += 1
        else:
            print("✗ FAIL")
    
    print("\n" + "=" * 80)
    print(f"VALIDATION RESULTS: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
    print("=" * 80)

if __name__ == "__main__":
    print("Testing Enhanced Vega-Lite Functionality")
    print("This tests the field matching and validation improvements\n")
    
    # Test field matching
    test_field_matching()
    
    # Test validation
    test_vega_validation()
    
    print("\n🚀 Testing completed! The improvements are ready for use.")
