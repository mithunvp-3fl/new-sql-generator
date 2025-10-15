# Implementation Guide: Few-Shot Prompts for Vega Specs

## Current Issues with Vega Spec Generation

Based on the codebase analysis, here are the current challenges:

1. **Inconsistent Chart Type Selection**: The current prompt has rules but lacks concrete examples
2. **Field Name Mismatches**: Generated specs sometimes use incorrect field names
3. **Missing Context**: No examples showing the expected input-output relationship
4. **Limited Chart Variety**: Current examples focus mainly on basic charts

## Recommended Implementation Steps

### Step 1: Update the System Prompt

Replace the current system prompt in `app/services/sql_generator.py` (lines 47-115) with the enhanced version that includes few-shot examples.

### Step 2: Add More Comprehensive Examples

The few-shot examples should cover these scenarios:

#### A. Time Series Patterns
- Monthly/yearly trends
- Seasonal analysis
- Growth over time

#### B. Ranking/Comparison Patterns  
- Top N queries
- Bottom N queries
- Comparative analysis

#### C. Distribution Patterns
- Status distributions
- Category breakdowns
- Percentage compositions

#### D. Correlation Patterns
- Two-metric relationships
- Scatter plot scenarios
- Performance correlations

#### E. Null Cases
- Single value queries
- Count queries without grouping
- Schema information requests

### Step 3: Improve Field Name Matching

The current `_match_field_to_column` method needs enhancement:

```python
def _match_field_to_column(self, field_name: str, columns: List[str]) -> Optional[str]:
    """Enhanced field matching with better heuristics"""
    # Exact match first
    if field_name in columns:
        return field_name
    
    # Case-insensitive match
    for col in columns:
        if field_name.lower() == col.lower():
            return col
    
    # Partial match (field contains column or vice versa)
    for col in columns:
        if field_name.lower() in col.lower() or col.lower() in field_name.lower():
            return col
    
    # Semantic matching for common patterns
    semantic_mappings = {
        'count': ['total', 'num', 'quantity'],
        'amount': ['sales', 'revenue', 'value', 'price'],
        'date': ['time', 'created', 'updated'],
        'name': ['title', 'label', 'description']
    }
    
    for pattern, alternatives in semantic_mappings.items():
        if pattern in field_name.lower():
            for alt in alternatives:
                for col in columns:
                    if alt in col.lower():
                        return col
    
    return None
```

### Step 4: Add Validation Layer

Create a validation function to ensure generated Vega specs are valid:

```python
def validate_vega_spec(self, spec: Dict[str, Any], columns: List[str]) -> bool:
    """Validate that the Vega-Lite spec is properly formed"""
    try:
        # Check required fields
        if not spec.get('$schema') or not spec.get('mark') or not spec.get('encoding'):
            return False
        
        # Validate encoding fields exist in columns
        encoding = spec.get('encoding', {})
        for axis in ['x', 'y', 'color', 'theta']:
            if axis in encoding and 'field' in encoding[axis]:
                field = encoding[axis]['field']
                if field not in columns:
                    return False
        
        return True
    except Exception:
        return False
```

### Step 5: Testing Strategy

Create comprehensive tests for different question types:

```python
test_cases = [
    {
        "question": "Show monthly sales for 2024",
        "expected_chart_type": "line",
        "expected_fields": ["month", "sales"]
    },
    {
        "question": "Top 10 customers by revenue", 
        "expected_chart_type": "bar",
        "expected_orientation": "horizontal"
    },
    {
        "question": "Order status breakdown",
        "expected_chart_type": "arc",
        "expected_encoding": ["theta", "color"]
    }
]
```

## Benefits of Few-Shot Approach

1. **Consistency**: Examples provide clear patterns for the LLM to follow
2. **Quality**: Concrete examples reduce hallucination and improve accuracy
3. **Coverage**: Examples cover the most common visualization scenarios
4. **Maintainability**: Easy to add new examples for new chart types
5. **Performance**: Reduces the need for multiple iterations to get correct specs

## Monitoring and Improvement

1. **Log Generated Specs**: Track which specs are generated successfully
2. **User Feedback**: Monitor which visualizations users find most useful
3. **Error Analysis**: Identify common failure patterns
4. **Iterative Improvement**: Add new examples based on real usage patterns

## Next Steps

1. Implement the enhanced system prompt with few-shot examples
2. Test with various question types to ensure quality
3. Monitor performance and user satisfaction
4. Iterate and improve based on real-world usage
5. Consider adding domain-specific examples for your use case
