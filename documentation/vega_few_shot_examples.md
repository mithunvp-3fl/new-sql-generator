# Few-Shot Prompts for Vega-Lite Specifications

## Example 1: Time Series Data (Line Chart)

**User Question:** "Show monthly sales trends for 2024"

**Expected Response:**
```
SQL:
SELECT 
    MONTH(FROM_UNIXTIME(audit_date/1000)) as month,
    SUM(amount) as total_sales
FROM sales 
WHERE YEAR(FROM_UNIXTIME(audit_date/1000)) = 2024
GROUP BY MONTH(FROM_UNIXTIME(audit_date/1000))
ORDER BY month

VEGA_LITE:
{
  "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
  "mark": {"type": "line", "point": true, "tooltip": true},
  "encoding": {
    "x": {
      "field": "month", 
      "type": "ordinal", 
      "axis": {"labelAngle": 0},
      "title": "Month"
    },
    "y": {
      "field": "total_sales", 
      "type": "quantitative",
      "title": "Total Sales"
    }
  },
  "title": "Monthly Sales Trends for 2024"
}
```

## Example 2: Top N Rankings (Horizontal Bar Chart)

**User Question:** "Get top 10 products by sales"

**Expected Response:**
```
SQL:
SELECT 
    product_name,
    SUM(quantity * price) as total_sales
FROM products p
JOIN order_items oi ON p.id = oi.product_id
GROUP BY product_name
ORDER BY total_sales DESC
LIMIT 10

VEGA_LITE:
{
  "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
  "mark": "bar",
  "encoding": {
    "y": {
      "field": "product_name", 
      "type": "nominal", 
      "sort": "-x",
      "title": "Product"
    },
    "x": {
      "field": "total_sales", 
      "type": "quantitative",
      "title": "Total Sales"
    }
  },
  "title": "Top 10 Products by Sales"
}
```

## Example 3: Categorical Distribution (Pie Chart)

**User Question:** "Show order status distribution"

**Expected Response:**
```
SQL:
SELECT 
    status,
    COUNT(*) as count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM orders), 1) as percentage
FROM orders
GROUP BY status

VEGA_LITE:
{
  "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
  "mark": {"type": "arc", "innerRadius": 50, "tooltip": true},
  "encoding": {
    "theta": {
      "field": "count", 
      "type": "quantitative"
    },
    "color": {
      "field": "status", 
      "type": "nominal",
      "title": "Status"
    }
  },
  "title": "Order Status Distribution"
}
```

## Example 4: Comparison (Vertical Bar Chart)

**User Question:** "Compare sales by region"

**Expected Response:**
```
SQL:
SELECT 
    region,
    SUM(amount) as total_sales
FROM sales s
JOIN customers c ON s.customer_id = c.id
GROUP BY region
ORDER BY total_sales DESC

VEGA_LITE:
{
  "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
  "mark": "bar",
  "encoding": {
    "x": {
      "field": "region", 
      "type": "nominal", 
      "axis": {"labelAngle": 0},
      "title": "Region"
    },
    "y": {
      "field": "total_sales", 
      "type": "quantitative",
      "title": "Total Sales"
    }
  },
  "title": "Sales by Region"
}
```

## Example 5: Correlation (Scatter Plot)

**User Question:** "Show relationship between price and sales volume"

**Expected Response:**
```
SQL:
SELECT 
    price,
    SUM(quantity) as sales_volume
FROM products p
JOIN order_items oi ON p.id = oi.product_id
GROUP BY price
HAVING COUNT(*) > 5

VEGA_LITE:
{
  "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
  "mark": {"type": "point", "tooltip": true},
  "encoding": {
    "x": {
      "field": "price", 
      "type": "quantitative", 
      "axis": {"labelAngle": 0},
      "title": "Price"
    },
    "y": {
      "field": "sales_volume", 
      "type": "quantitative",
      "title": "Sales Volume"
    }
  },
  "title": "Price vs Sales Volume Relationship"
}
```

## Example 6: Single Value Query (No Visualization)

**User Question:** "What is the total number of customers?"

**Expected Response:**
```
SQL:
SELECT COUNT(*) as total_customers FROM customers

VEGA_LITE:
null
```

## Key Patterns for Few-Shot Learning:

1. **Always include proper axis labels and titles**
2. **Use labelAngle: 0 for horizontal X-axis labels**
3. **Choose appropriate chart types based on data patterns**
4. **Return null for single-value queries**
5. **Include tooltips for interactive charts**
6. **Use descriptive titles based on the user question**
7. **Sort data appropriately (e.g., "-x" for descending order in rankings)**
