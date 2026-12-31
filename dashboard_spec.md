# Tableau Dashboard Specification

**Dashboard:** Regional 10-Minute Delivery SLA Diagnostic  
**Canvas:** 1200 × 768 px  
**Data:** `orders_clean.csv`; delivered orders only for SLA views  
**Default SLA:** `delivery_minutes <= 10`; target 90%

## C1. Worksheets

| Worksheet | Question answered | Chart type | Columns shelf | Rows shelf | Marks (colour) | Filters | Values the view shows |
|---|---|---|---|---|---|---|---|
| 1. Overall SLA KPI | Are we meeting the 90% target? | KPI big number with target reference line | None | None | Large compliance number; red below 90%, green at/above 90% | City, date range, status=delivered | Overall 84.2555%; on-time 16,659 of 19,772; target 90% |
| 2. Weekly SLA | Is compliance changing week by week? | Line chart | Project week (1–4) | Compliance % | Line by selected city; target reference line at 90% | City, date range | W1 86.5073%; W2 85.5242%; W3 83.7285%; W4 81.2589% |
| 3. Day-part SLA | Which time window has the lowest compliance? | Horizontal bar chart | Compliance % | Day-part | Red below 90%, green at/above 90% | City, date range | Morning 92.1915%; Midday 92.6222%; Afternoon 92.8323%; Evening 70.2586%; Night 92.8875% |
| 4. Cluster SLA | Which clusters need attention? | Horizontal bar chart | Compliance % | Cluster | Red below 90%, green at/above 90%; sort by excess late orders descending | City, date range, Top-N | Bengaluru: Whitefield 74.4552%, Koramangala 88.3138%, Indiranagar 88.4952%, HSR Layout 88.5253%; Mumbai: Lower Parel 83.4254%, Andheri West 83.6172%, Powai 83.6585%, Bandra 83.7153% |
| 5. Category SLA | Which product categories miss the promise? | Horizontal bar chart | Compliance % | Category | Red below 90%, green at/above 90% | City, date range | Fruits & Vegetables 80.0723%; Ice Cream & Frozen 83.0750%; Personal Care & Household 84.8162%; Grocery & Staples 85.5590%; Dairy & Bakery 85.9547%; Snacks & Beverages 86.0613% |

## C2. Interactivity and annotations

- **City filter:** A single-select or multi-select City filter with values Mumbai and Bengaluru, applied to all five worksheets. Default: All.
- **Top-N parameter:** Integer parameter, current value **5**, minimum **3**, maximum **8**, step **1**. The cluster worksheet filters to the Top N clusters by **excess late orders** (descending), not by compliance alone. The parameter affects only the cluster worksheet.
- **Mark annotation (overall KPI):** “Overall SLA is 84.2555%, 5.7445 percentage points below the 90% target.” Refers to 16,659 on-time deliveries out of 19,772 delivered.
- **Point annotation (weekly line):** “Week 1 to Week 4 compliance declined from 86.5073% to 81.2589% (5.2484 percentage points).” Refers to the W1 and W4 points.
- **Area annotation (Evening bar):** “Evening is the principal time-of-day outlier: 70.2586% compliance across 7,387 delivered orders.” Refers to the Evening bar.

## C3. Layout and refresh

| Placement order | Component | Approximate position and size (px) | Reason |
|---:|---|---|---|
| 1 | Title, date range and City filter | x=24, y=16, w=1152, h=64 | Establish scope and controls before interpreting figures |
| 2 | Overall SLA KPI and 90% target | x=24, y=96, w=1152, h=112 | Put the headline result and target in the first visual scan |
| 3 | Weekly SLA trend | x=24, y=224, w=560, h=232 | Show whether the problem is worsening over time |
| 4 | Day-part SLA | x=600, y=224, w=576, h=232 | Surface the largest operational time window gap beside the trend |
| 5 | Cluster SLA | x=24, y=472, w=560, h=272 | Identify the store cluster requiring focused investigation |
| 6 | Category SLA | x=600, y=472, w=576, h=272 | Complete the diagnosis with product mix context |

**Refresh recommendation:** Refresh daily after the previous day's orders are final. Daily refresh is frequent enough for regional operations review while avoiding the extra ingestion, compute, monitoring and support cost of a real-time pipeline.