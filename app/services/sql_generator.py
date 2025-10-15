from typing import Optional, List, Dict, Any
from openai import OpenAI
import time
import json
import re
from app.utils.schema_generator import DatabaseSchemaGenerator
from app.services.redis_cache import RedisCacheService
from app.core.config import get_settings


class SQLGeneratorService:
    """Service for generating SQL queries using OpenAI"""

    def __init__(
        self,
        openai_api_key: str,
        model: str = "gpt-4",
        redis_cache: Optional[RedisCacheService] = None
    ):
        self.client = OpenAI(api_key=openai_api_key)
        self.model = model
        self.redis_cache = redis_cache

    def generate_sql(
        self,
        question: str,
        schema_context: str
    ) -> tuple[str, float, str, Optional[Dict[str, Any]]]:
        """
        Generate SQL query from natural language question

        Returns:
            tuple: (sql_query, execution_time, llm_response, vega_lite_spec)
        """
        start_time = time.time()

        # Build the prompt
        prompt = self._build_prompt(question, schema_context)
        print(prompt)

        # Call OpenAI API
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": """You are an expert SQL query generator with data visualization capabilities. Your task is to convert natural language questions into accurate SQL queries and suggest appropriate Vega-Lite visualizations.

Response Format:
You must respond with EXACTLY this format:
SQL:
[Your SQL query here]

VEGA_LITE:
[Your Vega-Lite JSON spec here, or null if visualization not needed]

## Few-Shot Examples:

### Example 1: Time Series Query
Question: "Show monthly sales trends for 2024"
SQL:
SELECT MONTH(FROM_UNIXTIME(audit_date/1000)) as month, SUM(amount) as total_sales
FROM sales WHERE YEAR(FROM_UNIXTIME(audit_date/1000)) = 2024
GROUP BY MONTH(FROM_UNIXTIME(audit_date/1000)) ORDER BY month

VEGA_LITE:
{
  "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
  "mark": {"type": "line", "point": true, "tooltip": true},
  "encoding": {
    "x": {"field": "month", "type": "ordinal", "axis": {"labelAngle": 0}, "title": "Month"},
    "y": {"field": "total_sales", "type": "quantitative", "title": "Total Sales"}
  },
  "title": "Monthly Sales Trends for 2024"
}

### Example 2: Top N Rankings
Question: "Get top 10 products by sales"
SQL:
SELECT product_name, SUM(quantity * price) as total_sales
FROM products p JOIN order_items oi ON p.id = oi.product_id
GROUP BY product_name ORDER BY total_sales DESC LIMIT 10

VEGA_LITE:
{
  "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
  "mark": "bar",
  "encoding": {
    "y": {"field": "product_name", "type": "nominal", "sort": "-x", "title": "Product"},
    "x": {"field": "total_sales", "type": "quantitative", "title": "Total Sales"}
  },
  "title": "Top 10 Products by Sales"
}

### Example 3: Distribution/Proportions
Question: "Show order status distribution"
SQL:
SELECT status, COUNT(*) as count FROM orders GROUP BY status

VEGA_LITE:
{
  "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
  "mark": {"type": "arc", "innerRadius": 50, "tooltip": true},
  "encoding": {
    "theta": {"field": "count", "type": "quantitative"},
    "color": {"field": "status", "type": "nominal", "title": "Status"}
  },
  "title": "Order Status Distribution"
}

### Example 4: Comparison
Question: "Compare sales by region"
SQL:
SELECT region, SUM(amount) as total_sales
FROM sales s JOIN customers c ON s.customer_id = c.id
GROUP BY region ORDER BY total_sales DESC

VEGA_LITE:
{
  "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
  "mark": "bar",
  "encoding": {
    "x": {"field": "region", "type": "nominal", "axis": {"labelAngle": 0}, "title": "Region"},
    "y": {"field": "total_sales", "type": "quantitative", "title": "Total Sales"}
  },
  "title": "Sales by Region"
}

### Example 5: Correlation
Question: "Show relationship between price and sales volume"
SQL:
SELECT price, SUM(quantity) as sales_volume
FROM products p JOIN order_items oi ON p.id = oi.product_id
GROUP BY price HAVING COUNT(*) > 5

VEGA_LITE:
{
  "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
  "mark": {"type": "point", "tooltip": true},
  "encoding": {
    "x": {"field": "price", "type": "quantitative", "axis": {"labelAngle": 0}, "title": "Price"},
    "y": {"field": "sales_volume", "type": "quantitative", "title": "Sales Volume"}
  },
  "title": "Price vs Sales Volume Relationship"
}

### Example 6: Single Value Query (No Visualization)
Question: "What is the total number of customers?"
SQL:
SELECT COUNT(*) as total_customers FROM customers

VEGA_LITE:
null

SQL Query Rules:
1. Generate only valid SQL queries for MySQL database
2. Use the provided schema information
3. Use proper SQL syntax and formatting
4. Consider performance and optimization
5. Use appropriate JOINs when querying multiple tables
6. Add appropriate WHERE clauses based on the question
7. IMPORTANT: Use backticks (`) around MySQL reserved keywords when used as column aliases or identifiers (e.g., `rank`, `order`, `group`, `key`, `value`, `type`)
8. IMPORTANT: For date/time comparisons in the schedule table, use the `audit_date` column (BIGINT - Unix timestamp in milliseconds). Convert it using FROM_UNIXTIME(audit_date/1000) for date operations. Examples:
   - For year filtering: WHERE YEAR(FROM_UNIXTIME(audit_date/1000)) = 2025
   - For month extraction: MONTH(FROM_UNIXTIME(audit_date/1000))
   - For date ranges: WHERE FROM_UNIXTIME(audit_date/1000) BETWEEN '2025-01-01' AND '2025-12-31'
   - DO NOT use audit_start_time column for date comparisons, use audit_date instead

Vega-Lite Visualization Guidelines:
- ALWAYS generate a Vega-Lite visualization when the query returns multiple rows with numeric or categorical data
- Return null ONLY for: single value queries (COUNT, SUM without GROUP BY), simple ID lookups, or schema queries
- Use actual column names from the SQL query in the encoding fields
- Include descriptive chart titles based on the question
- Choose the most appropriate chart type based on the data and question
- Follow the patterns shown in the examples above

CRITICAL: Always set "axis": {"labelAngle": 0} for X-axis to keep labels horizontal and readable.
"""
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.1,
            max_tokens=1500  # Increased to allow for complex SQL + visualization specs
        )

        # Get full response
        full_response = response.choices[0].message.content.strip()

        # Parse SQL and Vega-Lite from response
        sql_query, vega_lite_spec = self._parse_response(full_response)

        # If no visualization was generated but query looks visualizable, create a default one
        if vega_lite_spec is None:
            vega_lite_spec = self._generate_default_visualization(sql_query, question)

        execution_time = time.time() - start_time

        return sql_query, execution_time, full_response, vega_lite_spec

    def _build_prompt(
        self,
        question: str,
        schema_context: str
    ) -> str:
        """Build the prompt for OpenAI"""
        prompt_parts = []

        # Add schema context
        prompt_parts.append("DATABASE SCHEMA:")
        prompt_parts.append(schema_context)
        prompt_parts.append("")

        # Add the question
        prompt_parts.append("QUESTION:")
        prompt_parts.append(question)
        prompt_parts.append("")
        prompt_parts.append("Generate the SQL query for this question:")

        return "\n".join(prompt_parts)

    def _parse_response(self, response: str) -> tuple[str, Optional[Dict[str, Any]]]:
        """
        Parse the LLM response to extract SQL and Vega-Lite spec

        Expected format:
        SQL:
        [SQL query]

        VEGA_LITE:
        [JSON spec or null]
        """
        sql_query = ""
        vega_lite_spec = None

        try:
            # Split by sections
            if "SQL:" in response and "VEGA_LITE:" in response:
                parts = response.split("VEGA_LITE:")
                sql_part = parts[0].replace("SQL:", "").strip()
                vega_part = parts[1].strip()

                # Clean SQL query
                sql_query = self._clean_sql_query(sql_part)

                # Parse Vega-Lite JSON
                if vega_part and vega_part.lower() != "null":
                    # Remove markdown code blocks if present
                    vega_part = re.sub(r'```json\s*', '', vega_part)
                    vega_part = re.sub(r'```\s*', '', vega_part)
                    vega_part = vega_part.strip()

                    try:
                        vega_lite_spec = json.loads(vega_part)
                    except json.JSONDecodeError as e:
                        print(f"Warning: Could not parse Vega-Lite JSON: {e}")
                        vega_lite_spec = None
            else:
                # Fallback: treat entire response as SQL
                sql_query = self._clean_sql_query(response)

        except Exception as e:
            print(f"Warning: Error parsing response: {e}")
            sql_query = self._clean_sql_query(response)

        return sql_query, vega_lite_spec

    def _clean_sql_query(self, sql_query: str) -> str:
        """Clean up the SQL query response"""
        # Remove markdown code blocks
        sql_query = sql_query.replace("```sql", "").replace("```", "")

        # Replace literal \n with actual newlines
        sql_query = sql_query.replace("\\n", "\n")

        # Replace literal \t with actual tabs
        sql_query = sql_query.replace("\\t", "\t")

        # Remove leading/trailing whitespace
        sql_query = sql_query.strip()

        # Note: MySQL reserved keyword fixing disabled - LLM is instructed to handle this in the prompt
        # The automatic fixing was causing issues with function names like DAY(), MONTH(), etc.
        # sql_query = self._fix_mysql_reserved_keywords(sql_query)

        return sql_query

    def _fix_mysql_reserved_keywords(self, sql_query: str) -> str:
        """
        Fix MySQL reserved keywords used as column aliases by adding backticks

        Common reserved keywords that are often used as aliases:
        - rank, order, group, index, key, value, etc.
        """
        # List of common MySQL reserved keywords that might be used as aliases
        reserved_keywords = [
            'rank', 'order', 'group', 'index', 'key', 'value', 'type',
            'date', 'time', 'year', 'month', 'day', 'hour', 'minute',
            'count', 'sum', 'avg', 'min', 'max', 'first', 'last'
        ]

        for keyword in reserved_keywords:
            # Pattern to match reserved keyword used as alias (case-insensitive)
            # Matches: "as rank", "AS rank", "rank," "rank\n", "rank FROM"
            patterns = [
                (rf'\bAS\s+{keyword}\b', f'AS `{keyword}`'),  # AS rank
                (rf'\bas\s+{keyword}\b', f'as `{keyword}`'),  # as rank
                (rf'\s+{keyword}(\s*,)', f' `{keyword}`\\1'),  # rank,
                (rf'\s+{keyword}(\s+FROM\b)', f' `{keyword}`\\1'),  # rank FROM
                (rf'\s+{keyword}(\s+WHERE\b)', f' `{keyword}`\\1'),  # rank WHERE
                (rf'\s+{keyword}(\s*\))', f' `{keyword}`\\1'),  # rank)
                (rf'\s+{keyword}(\s*\n)', f' `{keyword}`\\1'),  # rank\n
            ]

            for pattern, replacement in patterns:
                sql_query = re.sub(pattern, replacement, sql_query, flags=re.IGNORECASE)

        return sql_query

    def _generate_default_visualization(self, sql_query: str, question: str) -> Optional[Dict[str, Any]]:
        """
        Generate a default Vega-Lite visualization based on SQL query structure

        Args:
            sql_query: The SQL query
            question: The original question

        Returns:
            Vega-Lite spec or None
        """
        try:
            sql_upper = sql_query.upper()
            question_lower = question.lower()

            # Don't create viz for simple queries
            if 'GROUP BY' not in sql_upper and 'JOIN' not in sql_upper:
                return None

            # Extract column names from SELECT clause
            select_match = re.search(r'SELECT\s+(.+?)\s+FROM', sql_query, re.IGNORECASE | re.DOTALL)
            if not select_match:
                return None

            select_clause = select_match.group(1)

            # Parse column names (simplified - handles common cases)
            columns = []
            for part in select_clause.split(','):
                part = part.strip()
                # Get alias if exists (after AS or last word)
                if ' AS ' in part.upper():
                    col = part.split(' AS ')[-1].strip()
                elif ' as ' in part:
                    col = part.split(' as ')[-1].strip()
                else:
                    # Take last word
                    words = part.split()
                    col = words[-1].strip()

                # Remove backticks and quotes
                col = col.replace('`', '').replace('"', '').replace("'", '')
                if col and col != '*':
                    columns.append(col)

            if len(columns) < 2:
                return None

            # Detect column types from names
            time_keywords = ['month', 'year', 'date', 'time', 'day', 'week', 'quarter', 'period']
            has_time_column = any(keyword in col.lower() for col in columns for keyword in time_keywords)

            # 1. TIME SERIES - Line chart for trends over time
            if has_time_column and ('trend' in question_lower or 'over time' in question_lower or
                                    'monthly' in question_lower or 'yearly' in question_lower or
                                    'by month' in question_lower or 'by year' in question_lower):
                time_col = next((col for col in columns if any(kw in col.lower() for kw in time_keywords)), columns[0])
                value_col = columns[1] if len(columns) > 1 else columns[-1]

                return {
                    "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                    "mark": {"type": "line", "point": True, "tooltip": True},
                    "encoding": {
                        "x": {"field": time_col, "type": "ordinal", "axis": {"labelAngle": 0}},
                        "y": {"field": value_col, "type": "quantitative"}
                    },
                    "title": question
                }

            # 2. PROPORTIONS/PERCENTAGES - Pie chart
            if ('percent' in question_lower or 'proportion' in question_lower or
                'distribution' in question_lower or 'share' in question_lower or
                'breakdown' in question_lower):

                return {
                    "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                    "mark": {"type": "arc", "tooltip": True},
                    "encoding": {
                        "theta": {"field": columns[1], "type": "quantitative"},
                        "color": {"field": columns[0], "type": "nominal", "legend": {"orient": "right"}}
                    },
                    "view": {"stroke": None},
                    "title": question
                }

            # 3. TOP N / RANKINGS - Horizontal bar chart with sorting
            if ('top' in question_lower or 'highest' in question_lower or
                'lowest' in question_lower or 'best' in question_lower or
                'worst' in question_lower or 'rank' in question_lower):

                # Horizontal bar chart for rankings
                return {
                    "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                    "mark": "bar",
                    "encoding": {
                        "y": {"field": columns[0], "type": "nominal", "sort": "-x", "axis": {"labelLimit": 200}},
                        "x": {"field": columns[1], "type": "quantitative"},
                        "color": {"value": "#4C78A8"}
                    },
                    "title": question
                }

            # 4. COMPARISON BY CATEGORY - Vertical bar chart
            # Check for "by" or "based on" with category keywords
            has_grouping_keyword = ('by' in question_lower or 'based on' in question_lower or
                                   'grouped by' in question_lower or 'group by' in question_lower)
            has_category = ('type' in question_lower or 'category' in question_lower or
                           'status' in question_lower or 'vendor' in question_lower or
                           'severity' in question_lower or 'priority' in question_lower)

            if has_grouping_keyword and has_category:
                return {
                    "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                    "mark": "bar",
                    "encoding": {
                        "x": {"field": columns[0], "type": "nominal", "axis": {"labelAngle": 0}},
                        "y": {"field": columns[1], "type": "quantitative"},
                        "color": {"field": columns[0], "type": "nominal", "legend": None}
                    },
                    "title": question
                }

            # 5. MULTI-COLUMN GROUPED DATA - Grouped bar chart
            if len(columns) >= 3:
                return {
                    "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                    "mark": "bar",
                    "encoding": {
                        "x": {"field": columns[0], "type": "nominal", "axis": {"labelAngle": 0}},
                        "y": {"field": columns[-1], "type": "quantitative"},
                        "color": {"field": columns[1], "type": "nominal"},
                        "xOffset": {"field": columns[1]}
                    },
                    "title": question
                }

            # 6. DEFAULT - Simple vertical bar chart
            return {
                "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                "mark": "bar",
                "encoding": {
                    "x": {"field": columns[0], "type": "nominal", "axis": {"labelAngle": 0}},
                    "y": {"field": columns[1], "type": "quantitative"}
                },
                "title": question
            }

        except Exception as e:
            print(f"Warning: Could not generate default visualization: {e}")
            return None

    def embed_data_in_vega_spec(
        self,
        vega_spec: Dict[str, Any],
        data: List[Dict[str, Any]],
        columns: List[str],
        question: str = None
    ) -> Dict[str, Any]:
        """
        Embed actual query results into Vega-Lite spec

        Args:
            vega_spec: Original Vega-Lite specification
            data: Query results as list of dictionaries
            columns: Column names from query
            question: Original question (used as default title if not present)

        Returns:
            Updated Vega-Lite spec with embedded data and fixed field names
        """
        try:
            # Create a deep copy to avoid modifying the original
            import copy
            spec = copy.deepcopy(vega_spec)

            # Add the data to the spec
            spec["data"] = {"values": data}

            # Fix field names in encoding to match actual column names
            if "encoding" in spec:
                encoding = spec["encoding"]

                # Map old field names to actual column names
                # This is a heuristic approach - match by position or pattern
                for axis in ["x", "y", "color", "row", "column", "size", "opacity"]:
                    if axis in encoding and "field" in encoding[axis]:
                        old_field = encoding[axis]["field"]

                        # Try to find matching column
                        matched_col = self._match_field_to_column(old_field, columns)
                        if matched_col:
                            encoding[axis]["field"] = matched_col

            # Add width and height for better rendering
            if "width" not in spec:
                spec["width"] = "container"
            if "height" not in spec:
                spec["height"] = 400

            # Set title to question if not provided
            if question and "title" not in spec:
                spec["title"] = question

            # Validate the final spec
            if not self.validate_vega_spec(spec, columns):
                print("Warning: Generated Vega spec failed validation, returning original")
                return vega_spec

            return spec

        except Exception as e:
            print(f"Warning: Could not embed data in Vega-Lite spec: {e}")
            # Return original spec if embedding fails
            return vega_spec

    def _match_field_to_column(self, field_name: str, columns: List[str]) -> Optional[str]:
        """
        Enhanced field name matching with better heuristics

        Args:
            field_name: Field name from Vega spec (might have table prefix or be malformed)
            columns: Actual column names from query results

        Returns:
            Matched column name or None
        """
        # Direct match
        if field_name in columns:
            return field_name

        # Case-insensitive exact match
        for col in columns:
            if field_name.lower() == col.lower():
                return col

        # Remove table prefix (e.g., "s.seller_name" -> "seller_name")
        if "." in field_name:
            simple_name = field_name.split(".")[-1]
            if simple_name in columns:
                return simple_name
            # Case-insensitive match for simple name
            for col in columns:
                if simple_name.lower() == col.lower():
                    return col

        # Clean field name (remove function calls, AS keywords, etc.)
        cleaned = field_name.replace("(", "").replace(")", "").replace("*", "")
        cleaned = cleaned.split(" as ")[-1].split(" AS ")[-1].strip()

        if cleaned in columns:
            return cleaned

        # Case-insensitive match for cleaned name
        for col in columns:
            if cleaned.lower() == col.lower():
                return col

        # Partial match (field contains column or vice versa)
        field_lower = field_name.lower()
        for col in columns:
            col_lower = col.lower()
            if col_lower in field_lower or field_lower in col_lower:
                return col

        # Semantic matching for common patterns
        semantic_mappings = {
            'count': ['total', 'num', 'quantity', 'cnt'],
            'amount': ['sales', 'revenue', 'value', 'price', 'sum'],
            'date': ['time', 'created', 'updated', 'timestamp'],
            'name': ['title', 'label', 'description', 'desc'],
            'month': ['mon', 'monthly', 'period'],
            'year': ['yr', 'yearly', 'annual'],
            'status': ['state', 'condition', 'flag'],
            'type': ['category', 'kind', 'class'],
            'id': ['identifier', 'key', 'pk']
        }

        field_lower = field_name.lower()
        for pattern, alternatives in semantic_mappings.items():
            if pattern in field_lower:
                for alt in alternatives:
                    for col in columns:
                        if alt in col.lower():
                            return col

        # Pattern matching - look for key words with scoring
        # For "COUNT(*) as defect_count", match to column with "count" in it
        field_words = set(field_name.lower().replace('_', ' ').split())
        best_match = None
        best_score = 0

        for col in columns:
            col_words = set(col.lower().replace('_', ' ').split())
            intersection = field_words & col_words
            if intersection:
                # Score based on number of matching words and word importance
                score = len(intersection)
                # Boost score for important words
                important_words = {'sales', 'count', 'total', 'amount', 'value', 'name', 'date', 'time'}
                for word in intersection:
                    if word in important_words:
                        score += 2

                if score > best_score:
                    best_score = score
                    best_match = col

        if best_match:
            return best_match

        # Last resort: position-based matching for common patterns
        # If we have 2 columns and field is asking for the second one
        if len(columns) == 2:
            if any(word in field_lower for word in ['value', 'count', 'total', 'sum', 'amount']):
                # Likely the numeric column (usually second)
                return columns[1]
            elif any(word in field_lower for word in ['name', 'label', 'category', 'type']):
                # Likely the categorical column (usually first)
                return columns[0]

        return None

    def validate_vega_spec(self, spec: Dict[str, Any], columns: List[str]) -> bool:
        """
        Validate that the Vega-Lite spec is properly formed and uses valid field names

        Args:
            spec: Vega-Lite specification to validate
            columns: Available column names from the query

        Returns:
            True if spec is valid, False otherwise
        """
        try:
            # Check required fields
            if not spec.get('$schema'):
                print("Warning: Vega spec missing $schema")
                return False

            if not spec.get('mark'):
                print("Warning: Vega spec missing mark")
                return False

            if not spec.get('encoding'):
                print("Warning: Vega spec missing encoding")
                return False

            # Validate encoding fields exist in columns
            encoding = spec.get('encoding', {})
            for axis in ['x', 'y', 'color', 'theta', 'size', 'opacity']:
                if axis in encoding and 'field' in encoding[axis]:
                    field = encoding[axis]['field']
                    if field not in columns:
                        print(f"Warning: Field '{field}' in {axis} encoding not found in columns: {columns}")
                        return False

            # Check for common issues
            mark = spec.get('mark')
            if isinstance(mark, dict):
                mark_type = mark.get('type')
            else:
                mark_type = mark

            # Validate mark type is supported
            supported_marks = ['bar', 'line', 'point', 'arc', 'area', 'circle', 'square', 'tick']
            if mark_type not in supported_marks:
                print(f"Warning: Unsupported mark type: {mark_type}")
                return False

            return True

        except Exception as e:
            print(f"Warning: Error validating Vega spec: {e}")
            return False

    def parse_multi_questions(self, questions_input: str | List[Dict[str, str]]) -> List[Dict[str, str]]:
        """
        Parse multiple questions with row identifiers embedded in the text

        Args:
            questions_input: Either a string with embedded row numbers like:
                           "first row show me users, second row count orders, third row get products"
                           or a list of dicts like [{"row_id": "row1", "question": "question1"}]

        Returns:
            List of dicts with row_id and question

        Examples:
            Input: "first row show me all users, second row count orders"
            Output: [
                {"row_id": "row1", "question": "show me all users"},
                {"row_id": "row2", "question": "count orders"}
            ]

            Input: "1st row get products, 2nd row sum revenue"
            Output: [
                {"row_id": "row1", "question": "get products"},
                {"row_id": "row2", "question": "sum revenue"}
            ]
        """
        import re

        parsed_questions = []

        if isinstance(questions_input, list):
            # Already in list format
            return questions_input

        # Normalize the input
        text = questions_input.strip()

        # Patterns to match row identifiers at the beginning of sentences
        # Matches: "first row", "second row", "1st row", "2nd row", "row 1", "row 2", "row 3rd", etc.
        row_patterns = [
            r'\b(first|1st)\s+row\b',
            r'\b(second|2nd)\s+row\b',
            r'\b(third|3rd)\s+row\b',
            r'\b(fourth|4th)\s+row\b',
            r'\b(fifth|5th)\s+row\b',
            r'\b(sixth|6th)\s+row\b',
            r'\b(seventh|7th)\s+row\b',
            r'\b(eighth|8th)\s+row\b',
            r'\b(ninth|9th)\s+row\b',
            r'\b(tenth|10th)\s+row\b',
            r'\brow\s*(\d+)(st|nd|rd|th)?\b',  # row1, row 1, row 3rd, row 2nd, etc.
        ]

        # Word to number mapping
        word_to_num = {
            'first': 1, '1st': 1,
            'second': 2, '2nd': 2,
            'third': 3, '3rd': 3,
            'fourth': 4, '4th': 4,
            'fifth': 5, '5th': 5,
            'sixth': 6, '6th': 6,
            'seventh': 7, '7th': 7,
            'eighth': 8, '8th': 8,
            'ninth': 9, '9th': 9,
            'tenth': 10, '10th': 10,
        }

        # Find all row identifier positions
        row_markers = []
        for pattern in row_patterns:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                start_pos = match.start()
                matched_text = match.group(0).lower()

                # Extract row number
                # Check for "row 3rd", "row 2nd", "row 1st" format
                row_ordinal_match = re.search(r'row\s*(\d+)(st|nd|rd|th)?', matched_text)
                if row_ordinal_match:
                    # "row 3rd", "row 2nd", "row 1", "row1" format
                    row_num = int(row_ordinal_match.group(1))
                elif 'row' in matched_text and matched_text.split()[-1].isdigit():
                    # "row 1", "row 2" format (fallback)
                    row_num = int(matched_text.split()[-1])
                else:
                    # Word format: "first row", "1st row", "2nd row", "3rd row"
                    word = matched_text.split()[0]
                    row_num = word_to_num.get(word, len(row_markers) + 1)

                row_markers.append({
                    'position': start_pos,
                    'row_num': row_num,
                    'match_end': match.end()
                })

        # Sort by position
        row_markers.sort(key=lambda x: x['position'])

        if not row_markers:
            # No row markers found, return entire text as single question
            return [{
                "row_id": "row1",
                "question": text.strip()
            }]

        # Extract questions between row markers
        for i, marker in enumerate(row_markers):
            start = marker['match_end']

            # Find end position (either next marker or end of text)
            if i < len(row_markers) - 1:
                end = row_markers[i + 1]['position']
            else:
                end = len(text)

            # Extract and clean the question
            question = text[start:end].strip()

            # Remove leading comma, punctuation, or connecting words
            question = re.sub(r'^[,;\.\s]+(and\s+|or\s+)?', '', question)

            # Remove common leading phrases after row identifiers
            question = re.sub(r'^(should\s+have\s+|should\s+be\s+|will\s+have\s+|will\s+be\s+)', '', question, flags=re.IGNORECASE)

            # Remove trailing connecting words and punctuation
            # This handles cases like "question text and the" or "question, the"
            question = re.sub(r'\s+(and|or)\s+the\s*$', '', question, flags=re.IGNORECASE)
            question = re.sub(r',\s*the\s*$', '', question, flags=re.IGNORECASE)
            question = re.sub(r'\s+(and|or)\s*$', '', question, flags=re.IGNORECASE)
            question = re.sub(r'[,;\s]+$', '', question)

            if question:  # Only add non-empty questions
                parsed_questions.append({
                    "row_id": f"row{marker['row_num']}",
                    "question": question
                })

        return parsed_questions

    def generate_with_context(
        self,
        question: str,
        database_url: str,
        use_semantic_search: bool = False,
        max_similar_queries: int = 3,
        schema_file: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate SQL with full context (schema + similar queries)

        Args:
            question: Natural language question
            database_url: Database connection URL
            use_semantic_search: Whether to use semantic search for similar queries
            max_similar_queries: Maximum number of similar queries to include
            schema_file: Optional path to schema file. If provided, loads schema from file instead of database

        Returns:
            dict: Contains sql_query, execution_time, similar_queries, schema_context
        """
        # Get settings for smart schema selection
        settings = get_settings()

        # Check if schema_file contains patterns (glob or multiple files)
        if schema_file and ('*' in schema_file or '?' in schema_file or ',' in schema_file):
            # Use SchemaFileManager for pattern-based loading
            from app.utils.schema_file_manager import load_schema_from_patterns

            try:
                print(f"Loading schemas from pattern(s): {schema_file}")
                schema_context = load_schema_from_patterns(
                    schema_patterns=schema_file,
                    question=question,
                    use_smart_selection=settings.use_smart_schema_selection,
                    max_tables=settings.max_tables_in_context
                )
            except Exception as e:
                print(f"Warning: Could not load schemas from patterns: {e}")
                print("Falling back to database connection...")
                schema_gen = DatabaseSchemaGenerator(database_url)
                schema_gen.connect()
                schema_context = schema_gen.generate_schema_context(
                    question=question,
                    use_smart_selection=settings.use_smart_schema_selection,
                    max_tables=settings.max_tables_in_context
                )
        elif schema_file:
            # Single schema file
            schema_gen = DatabaseSchemaGenerator(database_url, schema_file=schema_file)
            try:
                schema_context = schema_gen.generate_schema_context_from_file(
                    question=question,
                    use_smart_selection=settings.use_smart_schema_selection,
                    max_tables=settings.max_tables_in_context
                )
            except (FileNotFoundError, ValueError) as e:
                print(f"Warning: Could not load schema from file: {e}")
                print("Falling back to database connection...")
                schema_gen.connect()
                schema_context = schema_gen.generate_schema_context(
                    question=question,
                    use_smart_selection=settings.use_smart_schema_selection,
                    max_tables=settings.max_tables_in_context
                )
        else:
            # No schema file - connect to database
            schema_gen = DatabaseSchemaGenerator(database_url)
            schema_gen.connect()
            schema_context = schema_gen.generate_schema_context(
                question=question,
                use_smart_selection=settings.use_smart_schema_selection,
                max_tables=settings.max_tables_in_context
            )

        # Check Redis cache first
        if self.redis_cache and settings.use_redis_cache:
            cached_response = self.redis_cache.get_cached_response(question, schema_context)
            if cached_response:
                # Clean the cached SQL query
                if "sql_query" in cached_response:
                    cached_response["sql_query"] = self._clean_sql_query(cached_response["sql_query"])
                return cached_response

        # Generate SQL
        sql_query, execution_time, llm_response, vega_lite_spec = self.generate_sql(
            question,
            schema_context
        )

        # Cache the response in Redis (including Vega-Lite spec)
        if self.redis_cache and settings.use_redis_cache:
            self.redis_cache.cache_response(
                question=question,
                schema_context=schema_context,
                sql_query=sql_query,
                llm_response=llm_response,
                execution_time=execution_time,
                similar_queries=[],
                vega_lite_spec=vega_lite_spec
            )

        return {
            "sql_query": sql_query,
            "execution_time": execution_time,
            "llm_response": llm_response,
            "similar_queries": [],
            "schema_context": schema_context,
            "vega_lite_spec": vega_lite_spec,
            "from_cache": False
        }
