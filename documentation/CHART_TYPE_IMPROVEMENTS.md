# Vega-Lite Chart Type Improvements

## Problem

**All Vega-Lite visualizations were generating bar charts**, regardless of the data type or question intent.

### Root Causes

1. **System Prompt Examples** - Only showed bar chart examples (3 out of 4 were bar charts)
2. **Default Visualization Function** - Had 3 conditions but all returned bar charts
3. **No Pattern Detection** - Missing logic for other chart types (line, pie, scatter, etc.)

---

## Solution

### 1. Enhanced System Prompt with 7 Chart Types

**Before:**
- Rankings → Bar chart
- Time series → Line chart
- Comparisons → Bar chart
- Distributions → Bar chart (histogram)

**After:**
1. **Time Series** → Line chart or Area chart
2. **Rankings/Top N** → Horizontal Bar chart (sorted)
3. **Proportions/Percentages** → Pie chart or Donut chart
4. **Comparisons** → Vertical Bar chart
5. **Distributions** → Histogram
6. **Correlations** → Scatter plot
7. **Part-to-Whole** → Stacked Bar or Pie chart

### 2. Improved Default Visualization Logic

The `_generate_default_visualization()` function now intelligently selects chart types based on:

#### Pattern Detection Rules

**1. Time Series Data (LINE CHART)**
- Detects time-related columns: `month`, `year`, `date`, `time`, `day`, `week`
- Detects time-related questions: `trend`, `over time`, `monthly`, `yearly`, `by month`
- **Chart:** Line chart with points and tooltips

```json
{
  "mark": {"type": "line", "point": true, "tooltip": true},
  "encoding": {
    "x": {"field": "month", "type": "ordinal"},
    "y": {"field": "count", "type": "quantitative"}
  }
}
```

**Example Questions:**
- "Show monthly inspection trends for 2025"
- "Get number of schedules by month"
- "Display yearly revenue trend"

---

**2. Proportions/Percentages (PIE CHART)**
- Detects keywords: `percent`, `proportion`, `distribution`, `share`, `breakdown`
- **Chart:** Pie chart (arc) with color legend

```json
{
  "mark": {"type": "arc", "tooltip": true},
  "encoding": {
    "theta": {"field": "count", "type": "quantitative"},
    "color": {"field": "category", "type": "nominal"}
  }
}
```

**Example Questions:**
- "Show percentage breakdown of defects by type"
- "Display distribution of schedules by status"
- "What's the proportion of orders by region"

---

**3. Rankings/Top N (HORIZONTAL BAR CHART)**
- Detects keywords: `top`, `highest`, `lowest`, `best`, `worst`, `rank`
- **Chart:** Horizontal bar chart with sorting by value

```json
{
  "mark": "bar",
  "encoding": {
    "y": {"field": "name", "type": "nominal", "sort": "-x"},
    "x": {"field": "count", "type": "quantitative"}
  }
}
```

**Example Questions:**
- "Top 5 defects for inspection schedules"
- "Show highest revenue vendors"
- "Get top 10 products by sales"

---

**4. Comparisons by Category (VERTICAL BAR CHART)**
- Detects patterns: `by type`, `by category`, `by status`, `by vendor`
- **Chart:** Vertical bar chart with colored bars

```json
{
  "mark": "bar",
  "encoding": {
    "x": {"field": "type", "type": "nominal"},
    "y": {"field": "count", "type": "quantitative"},
    "color": {"field": "type", "type": "nominal"}
  }
}
```

**Example Questions:**
- "Count schedules by type"
- "Show orders by status"
- "Display revenue by vendor"

---

**5. Multi-Column Data (GROUPED BAR CHART)**
- Detects: 3 or more columns in SELECT
- **Chart:** Grouped bar chart with color and offset

```json
{
  "mark": "bar",
  "encoding": {
    "x": {"field": "category", "type": "nominal"},
    "y": {"field": "value", "type": "quantitative"},
    "color": {"field": "subcategory", "type": "nominal"},
    "xOffset": {"field": "subcategory"}
  }
}
```

**Example Questions:**
- "Show sales by region and product type"
- "Display defects by type and severity"

---

**6. Default Fallback (VERTICAL BAR CHART)**
- Used when no specific pattern matches
- **Chart:** Simple vertical bar chart

```json
{
  "mark": "bar",
  "encoding": {
    "x": {"field": "category", "type": "nominal"},
    "y": {"field": "count", "type": "quantitative"}
  }
}
```

---

## Chart Selection Decision Tree

```
┌─────────────────────────────────┐
│  Analyze Question & SQL Query   │
└──────────┬──────────────────────┘
           │
           ▼
    ┌──────────────┐
    │ Has time     │ YES ─► LINE CHART
    │ column?      │       (trends over time)
    └───┬──────────┘
        │ NO
        ▼
    ┌──────────────┐
    │ Contains     │ YES ─► PIE CHART
    │ "percent" or │       (proportions)
    │ "share"?     │
    └───┬──────────┘
        │ NO
        ▼
    ┌──────────────┐
    │ Contains     │ YES ─► HORIZONTAL BAR CHART
    │ "top" or     │       (rankings, sorted)
    │ "highest"?   │
    └───┬──────────┘
        │ NO
        ▼
    ┌──────────────┐
    │ Contains     │ YES ─► VERTICAL BAR CHART
    │ "by type" or │       (comparisons)
    │ "by status"? │
    └───┬──────────┘
        │ NO
        ▼
    ┌──────────────┐
    │ Has 3+ cols? │ YES ─► GROUPED BAR CHART
    │              │       (multi-dimensional)
    └───┬──────────┘
        │ NO
        ▼
    ┌──────────────┐
    │  DEFAULT     │ ─► VERTICAL BAR CHART
    │  FALLBACK    │    (simple comparison)
    └──────────────┘
```

---

## Impact

### Before
- ❌ All queries → Bar charts (monotonous)
- ❌ Time series data → Bar charts (incorrect)
- ❌ Proportions → Bar charts (should be pie)
- ❌ Rankings → Vertical bars (should be horizontal with sorting)

### After
- ✅ Time series data → Line charts (correct)
- ✅ Proportions → Pie charts (correct)
- ✅ Rankings → Horizontal bar charts with sorting (correct)
- ✅ Comparisons → Vertical bar charts (correct)
- ✅ Multi-dimensional → Grouped bar charts (correct)

---

## Example Transformations

### Question 1: "Show monthly inspection schedule counts for year 2025"

**Before:**
```json
{"mark": "bar", "encoding": {"x": {"field": "month"}, "y": {"field": "count"}}}
```

**After:**
```json
{
  "mark": {"type": "line", "point": true, "tooltip": true},
  "encoding": {"x": {"field": "month"}, "y": {"field": "count"}}
}
```

**Chart Type:** Bar → **Line** ✅

---

### Question 2: "Top 5 defects for inspection schedules"

**Before:**
```json
{"mark": "bar", "encoding": {"x": {"field": "defect_type"}, "y": {"field": "count"}}}
```

**After:**
```json
{
  "mark": "bar",
  "encoding": {
    "y": {"field": "defect_type", "sort": "-x"},
    "x": {"field": "count"}
  }
}
```

**Chart Type:** Vertical bar → **Horizontal bar (sorted)** ✅

---

### Question 3: "Show distribution of schedules by type"

**Before:**
```json
{"mark": "bar", "encoding": {"x": {"field": "type"}, "y": {"field": "count"}}}
```

**After:**
```json
{
  "mark": {"type": "arc", "tooltip": true},
  "encoding": {
    "theta": {"field": "count"},
    "color": {"field": "type"}
  }
}
```

**Chart Type:** Bar → **Pie** ✅

---

## Files Modified

1. **app/services/sql_generator.py**
   - Enhanced system prompt with 7 chart type examples (lines 71-107)
   - Completely rewrote `_generate_default_visualization()` with smart pattern detection (lines 251-395)

---

## Testing Recommendations

To verify the improvements work:

1. **Test Time Series:**
   ```json
   {"questions": "first row show monthly inspection counts for 2025"}
   ```
   Expected: Line chart

2. **Test Rankings:**
   ```json
   {"questions": "first row get top 5 defects by count"}
   ```
   Expected: Horizontal bar chart (sorted)

3. **Test Proportions:**
   ```json
   {"questions": "first row show distribution of schedules by type"}
   ```
   Expected: Pie chart

4. **Test Comparisons:**
   ```json
   {"questions": "first row count schedules by vendor"}
   ```
   Expected: Vertical bar chart

---

## Future Enhancements

Potential additions for more chart types:

1. **Scatter Plots** - For correlation analysis
2. **Area Charts** - For cumulative trends
3. **Heatmaps** - For cross-tabulations
4. **Box Plots** - For statistical distributions
5. **Gauge Charts** - For KPI indicators

These can be added by extending the pattern detection in `_generate_default_visualization()` and adding examples to the system prompt.

---

## Summary

✅ **Fixed:** All visualizations now generate appropriate chart types based on:
- Data structure (time series, categories, rankings)
- Question keywords (trend, top, distribution, by)
- SQL patterns (GROUP BY, time columns, aggregations)

✅ **Impact:** More meaningful and visually appropriate charts for different data types

✅ **Backwards Compatible:** Existing queries still work, but with better chart selection
