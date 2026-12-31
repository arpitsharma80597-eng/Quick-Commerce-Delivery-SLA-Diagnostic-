# Quick-Commerce Delivery SLA Diagnostic

**Program:** Applied AI & Data Intelligence, Vishlesan i-hub – IIT Patna  
**Batch:** WE-DA-EN-II-2608  
**Scenario:** Synthetic quick-commerce orders, Mumbai and Bengaluru  
**Period:** 2–29 November 2026  
**SLA:** Delivered within 10 minutes (`delivery_minutes <= 10`)  
**Currency:** INR

> **Data note:** The data is synthetic and is not Blinkit operational data. Any operational cause discussed below is labelled **Hypothesis** because the supplied data contains no rider, weather, staffing or traffic fields.

## How to run

Use Python 3 with pandas and numpy installed. SQLite is included with Python.

```bash
python -m pip install pandas numpy
python make_data.py
python clean.py
python pipeline.py
python analysis.py
```

The scripts create `dark_stores.csv`, `orders_raw.csv`, `orders_clean.csv` and `qc.db`. `make_data.py` is the supplied generator and is unchanged. SQL queries are in `sql/`.

---

## A1. Clean the data

`clean.py` removes exact duplicate rows, removes `customer_id == "test_01"`, then replaces the raw city spelling with the authoritative city and cluster from `dark_stores.csv` through a many-to-one `store_id` merge.

**Reconciliation (actual run output):**

```text
raw_rows  duplicates_removed  tests_removed  clean_rows  cancelled  delivered
    20702                 240             30       20432        660      19772
```

**Why each step matters:**
- If exact duplicates were retained, repeated order records would inflate the order count and could distort the compliance rate.
- If test records were retained, 30 artificial, fast delivered records would inflate the delivered denominator and on-time count.
- If city were not replaced from the store master, `Mumbai`/`mumbai`/`Mumbai ` and `Bengaluru`/`Bangalore`/`bengaluru` would split city reporting; without the merge, cluster analysis would also lack its authoritative cluster field.

The clean file has 20,432 rows: 660 cancelled and 19,772 delivered. Cancelled orders have no delivery duration and are excluded from SLA denominators.

## A2. KPI card

| Field | SLA Compliance |
|---|---|
| Name | SLA Compliance |
| Definition | Share of delivered orders completed within the 10-minute promise |
| Question Answered | What percentage of delivered orders reached the customer within 10 minutes? |
| Formula | `COUNT(delivered where delivery_minutes <= 10) / COUNT(delivered) × 100` |
| Counted On | Delivered orders only; 2–29 November 2026 |
| Cut By | City, week, day-part, dark-store cluster and category |
| Target | 90% in each city |
| Starting Point | 84.2555% overall; Bengaluru 84.9160%; Mumbai 83.6031% |
| Owner | Regional Operations Director |
| Source | `orders_clean.csv`, generated from the supplied synthetic data |

`<= 10` gives **16,659 / 19,772 = 84.255513%**. `< 10` gives **16,486 / 19,772 = 83.380538%**. Exactly **173** delivered orders took 10.0 minutes. Publish `<= 10`, because the brief explicitly defines an order delivered in exactly 10 minutes as on time. Changing `<=` to `<` wrongly classifies those 173 orders as late.

## A3. Baseline in SQL

The SQL files `sql/01_baseline.sql` and `sql/02_weekly.sql` calculate overall, city and weekly compliance. `analysis.py` independently reproduces the overall and city values with pandas.

**Actual pandas and SQL run output:**

```text
A2 SLA
delivered=19772; on_time_le10=16659; compliance_le10=84.255513%
on_time_lt10=16486; compliance_lt10=83.380538%; exactly_10=173
\nA3 WEEKLY
      count   sum       mean
week                        
1      4936  4270 86.507293%
2      4960  4242 85.524194%
3      4935  4132 83.728470%
4      4941  4015 81.258854%
\nA3 CITY
           count   sum       mean
city                             
Bengaluru   9825  8343 84.916031%
Mumbai      9947  8316 83.603096%
\nA3 SQL-PANDAS CHECK
SQL weekly:
 project_week    n   ot     comp
            1 4936 4270 0.865073
            2 4960 4242 0.855242
            3 4935 4132 0.837285
            4 4941 4015 0.812589
    n    ot     comp
19772 16659 0.842555
     city    n   ot     comp
Bengaluru 9825 8343 0.849160
   Mumbai 9947 8316 0.836031
\n
```

The overall SQL result is 16,659 on-time out of 19,772 delivered (84.2555%). City results match pandas: Bengaluru 8,343/9,825 (84.9160%); Mumbai 8,316/9,947 (83.6031%). `STRFTIME('%W')` returns calendar week numbers 44–47; subtracting 43 labels these project weeks 1–4.

## A4. Stakeholders

**Interest–influence grid**

| Quadrant | Stakeholders | Engagement action |
|---|---|---|
| High interest / high influence | Regional Operations Director; City Operations Heads | Manage closely: weekly review, agree actions and track owners |
| High interest / operational influence | Dark-store Managers | Involve in diagnosis and daily corrective-action follow-up |
| High influence / lower day-to-day interest | Finance | Keep satisfied: share costed options and expected operational impact |
| High interest / specialist influence | Data Team | Keep closely involved: validate definitions, refreshes and data quality |

**Ask / Need / Build**

| Ask | Need | Build |
|---|---|---|
| Diagnose falling 10-minute SLA in Mumbai and Bengaluru and identify the top three bottleneck patterns | Reliable, comparable compliance measures and segment-level evidence | Reconciled order dataset, SQL/pandas analysis, confidence intervals and a regional dashboard specification |

**Need sentence:** The regional operations director needs to review city and bottleneck performance weekly so that corrective actions can be prioritised against the 90% target.

---

## B1. By time of day (SQL)

The five day-parts are created with `CASE WHEN` and integer-cast `STRFTIME('%H', order_ts)` in `sql/03_daypart.sql`.

**Actual SQL query output:**

```text
  daypart  orders  late_orders  compliance_pct
  Morning    3509          274          92.192
   Midday    3253          240          92.622
Afternoon    3739          268          92.832
  Evening    7387         2197          70.259
    Night    1884          134          92.887
```

**Actual run output:**

```text
B1 DAYPART
           orders  late  compliance
daypart                            
Afternoon    3739   268    92.8323%
Evening      7387  2197    70.2586%
Midday       3253   240    92.6222%
Morning      3509   274    92.1915%
Night        1884   134    92.8875%
\n
```

Evening is the clear outlier at 70.2586% compliance; every other day-part is between 92.1915% and 92.8875%.

## B2. By dark-store cluster (SQL)

`sql/04_clusters.sql` uses a CTE and `DENSE_RANK() OVER (PARTITION BY city ORDER BY late_rate DESC)`.

**Actual SQL query output:**

```text
     city      cluster  orders  late_orders  compliance_pct  worst_to_best_rank
Bengaluru   Whitefield    2478          633          74.455                   1
Bengaluru  Koramangala    2473          289          88.314                   2
Bengaluru  Indiranagar    2399          276          88.495                   3
Bengaluru   HSR Layout    2475          284          88.525                   4
   Mumbai  Lower Parel    2534          420          83.425                   1
   Mumbai Andheri West    2466          404          83.617                   2
   Mumbai        Powai    2460          402          83.659                   3
   Mumbai       Bandra    2487          405          83.715                   4
```

**Actual run output:**

```text
B2 CLUSTERS
     city      cluster  orders  late compliance late_rate  rank
Bengaluru   Whitefield    2478   633   74.4552%  25.5448%     1
Bengaluru  Koramangala    2473   289   88.3138%  11.6862%     2
Bengaluru  Indiranagar    2399   276   88.4952%  11.5048%     3
Bengaluru   HSR Layout    2475   284   88.5253%  11.4747%     4
   Mumbai  Lower Parel    2534   420   83.4254%  16.5746%     1
   Mumbai Andheri West    2466   404   83.6172%  16.3828%     2
   Mumbai        Powai    2460   402   83.6585%  16.3415%     3
   Mumbai       Bandra    2487   405   83.7153%  16.2847%     4
\n
```

Bengaluru Whitefield stands apart at 74.4552% compliance, compared with 88.3138%–88.5253% for the other Bengaluru clusters. Mumbai's four rates are tightly grouped (83.4254%–83.7153%), so its rank ordering is mathematically valid but not a meaningful operational separation without uncertainty testing.

## B3. By category (pandas)

**Overall category results:**

```text
B3 CATEGORY
                           orders  late  compliance
category                                           
Fruits & Vegetables          3874   772    80.0723%
Ice Cream & Frozen           2387   404    83.0750%
Personal Care & Household    1877   285    84.8162%
Grocery & Staples            5429   784    85.5590%
Dairy & Bakery               2912   409    85.9547%
Snacks & Beverages           3293   459    86.0613%
\n
```

The two weakest categories are Fruits & Vegetables (80.0723%) and Ice Cream & Frozen (83.0750%).

**City split:**

```text
B3 WEAKEST CITY SPLIT
                               count     mean
category            city                     
Fruits & Vegetables Bengaluru   1906 85.9916%
                    Mumbai      1968 74.3394%
Ice Cream & Frozen  Bengaluru   1176 81.8878%
                    Mumbai      1211 84.2279%
\n
```

**Evening versus other hours:**

```text
B3 WEAKEST EVENING SPLIT
                             count     mean
category            period                 
Fruits & Vegetables Evening   1229 61.3507%
                    Other     2645 88.7713%
Ice Cream & Frozen  Evening   1186 72.3440%
                    Other     1201 93.6719%
\n
```

Fruits & Vegetables weakness is concentrated in Mumbai (74.3394% versus 85.9916% in Bengaluru), while Ice Cream & Frozen is weaker in Bengaluru (81.8878% versus 84.2279% in Mumbai), so neither category has the same city pattern. Both categories are much weaker in Evening than outside Evening; the apparent overall category weakness therefore does not hold uniformly across time and city.

## B4. Top 3 bottleneck patterns

Excess late orders = segment late orders − (segment orders × overall late rate). Overall late rate is `1 − 0.84255513 = 0.15744487`.

| Overall rank | Family | Segment | Orders | Late | Compliance | Excess late orders |
|---:|---|---|---:|---:|---:|---:|
| 1 | Day-part | Evening | 7,387 | 2,197 | 70.2586% | 1,033.955 |
| 2 | Cluster | Bengaluru / Whitefield | 2,478 | 633 | 74.4552% | 242.852 |
| 3 | City × category | Mumbai / Fruits & Vegetables | 1,968 | 505 | 74.3394% | 195.148 |

- **Evening:** 7,387 delivered orders have only 70.2586% compliance, creating the largest excess late volume. **Hypothesis:** the evening demand peak may create preparation or dispatch congestion.
- **Bengaluru / Whitefield:** 2,478 orders have 74.4552% compliance, far below the other Bengaluru clusters. **Hypothesis:** the cluster's longer delivery distances may contribute to delay; the supplied data does not prove the cause.
- **Mumbai / Fruits & Vegetables:** 1,968 orders have 74.3394% compliance. **Hypothesis:** category-specific preparation/handling or evening demand mix may contribute; the dataset cannot isolate the cause.

**Actual evidence output, including the confidence intervals:**

```text
B4 TOP 3 + B5 CI (minutes; segment minus comparison)
Day-part | Evening | orders=7387 | late=2197 | compliance=70.2586% | excess_late=1033.955 | gap=2.077 min | 95% CI [2.001, 2.153]
Cluster | Whitefield | orders=2478 | late=633 | compliance=74.4552% | excess_late=242.852 | gap=1.342 min | 95% CI [1.233, 1.450]
City × category | Mumbai / Fruits & Vegetables | orders=1968 | late=505 | compliance=74.3394% | excess_late=195.148 | gap=1.326 min | 95% CI [1.201, 1.451]
\nB5 ICE CREAM VS GROCERY
All hours: gap=0.230 min; 95% CI [0.098, 0.361]
Outside Evening: gap=-0.110 min; 95% CI [-0.245, 0.024]
\n
```

## B5. Evidence check

For each top pattern, the 95% interval is the mean delivery-time gap (segment minus comparison) ± 1.96 × standard error, using sample standard deviations.

| Pattern | Comparison group | Mean gap (minutes) | 95% CI (minutes) | Includes zero? |
|---|---|---:|---:|---|
| Evening | All other day-parts | 2.077 | [2.001, 2.153] | No |
| Bengaluru / Whitefield | All other clusters | 1.342 | [1.233, 1.450] | No |
| Mumbai / Fruits & Vegetables | Other categories in Mumbai | 1.326 | [1.201, 1.451] | No |
| Ice Cream & Frozen vs Grocery & Staples, all hours | Grocery & Staples, all hours | 0.230 | [0.098, 0.361] | No |
| Ice Cream & Frozen vs Grocery & Staples, outside Evening | Grocery & Staples, outside Evening | -0.110 | [-0.245, 0.024] | Yes |

The three selected patterns have positive intervals that exclude zero, supporting longer mean delivery times than their specified comparison groups. Ice Cream & Frozen is slower than Grocery & Staples across all hours, but the outside-Evening interval includes zero; this suggests its overall difference is associated with Evening rather than a clear all-day category bottleneck. An interval including zero means the observed gap is not clearly distinguishable from zero at this approximate 95% level; it does not prove the groups are identical.

---

## C1. Five dashboard worksheets

See `dashboard_spec.md` for the complete Tableau shelf-level specification. The five views show: overall 84.2555% against 90%; weekly compliance 86.5073%, 85.5242%, 83.7285%, 81.2589%; day-part compliance from 70.2586% Evening to 92.8875% Night; cluster compliance from 74.4552% Whitefield to 88.5253% HSR Layout; and category compliance from 80.0723% Fruits & Vegetables to 86.0613% Snacks & Beverages.

## C2. Interactivity

A global City filter applies to all worksheets. A Top-N integer parameter defaults to 5 and ranges from 3 to 8; it limits the cluster chart by excess late orders. Three annotations are specified in `dashboard_spec.md` with exact text and the values they refer to.

## C3. Layout and refresh

The dashboard is specified on a 1200 × 768 canvas in `dashboard_spec.md`. Recommend a daily refresh after the prior day's data is complete: it supports regular operations review without the infrastructure, monitoring and compute cost of real-time ingestion and refresh.

---

## D1. First-read prompt (under 180 words)

**Task:** Profile `orders_raw.csv` and provide a first read of data quality and delivery performance.

**Context:** Columns are `order_id` (text), `customer_id` (text), `store_id` (text), `city` (text), `order_ts` (datetime text), `category` (text), `items` (integer), `order_value_inr` (integer), `distance_km` (numeric), `delivery_minutes` (numeric or blank), and `status` (text: `delivered` or `cancelled`). An order is on time when delivered in `delivery_minutes <= 10`.

**Constraints:** Use only these columns. Compute all figures with code, not mental arithmetic. List assumptions instead of guessing. Say explicitly when a number cannot be computed from the available columns; do not invent causes or customer-satisfaction measures.

**Format:** Report row and column counts and date range; a column profile; quality issues; three headline numbers with the exact code used; and questions for the data owner.

## D2. Audit the unverified draft: exactly eight errors

1. **Claim:** “The file holds 20,702 orders from 2 to 29 November 2026.”  
   **Correct:** 20,702 is the raw **row/record** count, including 240 exact duplicate records and 30 test records; the cleaned file has 20,432 rows.  
   **Proof:** `len(raw)`, `raw.drop_duplicates()`, and `len(clean_df)` in `clean.py`.  
   **Error type:** Unit/quality interpretation.

2. **Claim:** “Mumbai delivered 3,380 orders.”  
   **Correct:** Mumbai has **9,947 delivered orders**.  
   **Proof:** `x.groupby("city").on_time.agg(["count","sum","mean"])` in `analysis.py`; the Mumbai count is 9,947.  
   **Error type:** Incorrect count.

3. **Claim:** “Average customer satisfaction is 4.2 out of 5 across all clusters.”  
   **Correct:** Customer satisfaction cannot be computed; no rating, feedback or satisfaction column exists.  
   **Proof:** Inspect `raw.columns`; none is a satisfaction field.  
   **Error type:** Unsupported metric / invented data.

4. **Claim:** “The average delivery takes 7.7 minutes, so the 10-minute promise is met for almost every order.”  
   **Correct:** The mean is approximately **7.68 minutes**, but only **84.2555%** of delivered orders meet the 10-minute promise; 15.7445% are late.  
   **Proof:** `x.delivery_minutes.mean()` and `(x.delivery_minutes <= 10).mean()` in `analysis.py`.  
   **Error type:** Invalid inference from an average to an SLA rate.

5. **Claim:** “The fastest delivery took 1.0 minute, a new record.”  
   **Correct:** The minimum delivered duration is **2.6 minutes**.  
   **Proof:** `x.delivery_minutes.min()` in `analysis.py`.  
   **Error type:** Incorrect statistic.

6. **Claim:** “Compliance fell from 86.5% in week 1 to 81.3% in week 4, a 12-point drop.”  
   **Correct:** The endpoint values are approximately right, but the decline is **5.2484 percentage points**, not 12 points (86.5073% − 81.2589%).  
   **Proof:** `x.groupby("week").on_time.mean()` in `analysis.py`.  
   **Error type:** Arithmetic / percentage-point error.

7. **Claim:** “Late deliveries are caused by a shortage of riders.”  
   **Correct:** Cause is unknown; rider availability is not recorded.  
   **Proof:** `raw.columns` contains no rider or staffing field.  
   **Error type:** Unsupported causal claim.

8. **Claim:** “Delays are skyrocketing everywhere, so the worst cluster should be closed.”  
   **Correct:** The data shows a week-by-week decline in overall compliance and a pronounced Whitefield cluster gap, not proof that delays are increasing in every segment. Closure cannot be justified from these fields; cost, capacity and causal evidence are absent.  
   **Proof:** Weekly and cluster groupings in `analysis.py`; compare the five day-part rates and eight cluster rates.  
   **Error type:** Overgeneralisation and unsupported decision.

## D3. Reusable pipeline

`pipeline.py` contains `clean(raw, stores)`, `check(raw, clean)` and `summarize(clean)`. The raw filename is set once as `RAW_FILE = "orders_raw.csv"`.

**Actual `python pipeline.py` output:**

```text
raw_rows  duplicates_removed  tests_removed  clean_rows  cancelled  delivered
    20702                 240             30       20432        660      19772
Overall compliance: 84.2555% (16659/19772)
City compliance:
            sum  count     mean
city                           
Bengaluru  8343   9825 84.9160%
Mumbai     8316   9947 83.6031%
Worst cluster: Bengaluru / Whitefield — 2478 orders, 633 late, 74.4552% compliance
```

## E1. Decision memo

### Decision Required

Prioritise the Evening operating window, Bengaluru Whitefield and Mumbai Fruits & Vegetables for targeted investigation. Overall compliance is below the 90% target; do not close a cluster based on this diagnostic alone.

### What We Found

Across 19,772 delivered synthetic orders, 84.2555% met the 10-minute promise. Bengaluru achieved 84.9160% and Mumbai 83.6031%, both below the 90% city target. Evening compliance was 70.2586%, while each other day-part was above 92%. Whitefield is a distinct Bengaluru outlier. Mumbai Fruits & Vegetables is the weakest city-category combination.

### Evidence

| Pattern | Orders | Compliance | Excess late orders | Comparison and 95% CI for mean-minute gap |
|---|---:|---:|---:|---|
| Evening | 7,387 | 70.2586% | 1,033.955 | Other day-parts: 2.001 to 2.153 min |
| Bengaluru / Whitefield | 2,478 | 74.4552% | 242.852 | Other clusters: 1.233 to 1.450 min |
| Mumbai / Fruits & Vegetables | 1,968 | 74.3394% | 195.148 | Other Mumbai categories: 1.201 to 1.451 min |

### Recommendation

- **Investigate** evening preparation and dispatch flow; City Operations Heads to report a root-cause review by **30 December 2026**. Cause unknown.
- **Audit** Whitefield order distance, dispatch and hand-off processes; Bengaluru City Operations Head to report by **1 January 2027**. Distance is a hypothesis, not a proven cause.
- **Review** Mumbai Fruits & Vegetables handling and time mix; Mumbai City Operations Head to report by **1 January 2027**. Cause unknown.
- **Validate** daily segment reporting and the 90% target with the Data Team; deliver a dashboard-ready data check by **5 January 2027**.

### Next Steps

Run a one-week operational pilot with baseline and post-change measures, then compare compliance and late-order counts using the same `<= 10` definition.

### Limitations

The data is synthetic and contains no rider, staffing, weather, traffic, preparation-stage or customer-feedback fields. The results identify associations, not causes. Confidence intervals compare mean delivery times and do not establish causality.

## E2. Explainer for a dark-store manager

84% compliance means that out of every 100 delivered orders, about 84 reached the customer within 10 minutes and about 16 took longer. The promise is checked order by order, not by looking only at the average.

An average below 8 minutes can still hide a meaningful group of late orders. For example, many very fast deliveries can pull the average down even when other orders take more than 10 minutes. That is why the percentage meeting the promise is the main SLA measure.

A 95% confidence interval gives a reasonable range for the difference in average delivery time between two groups, based on the sample. If the interval is entirely above zero, the segment's mean is higher than the comparison group's in this analysis. If it crosses zero, the data does not clearly distinguish the mean times at this approximate 95% level. It does not tell us why a delay happened.

## E3. Extension X2: index

The index extension is implemented and tested in `analysis.py`. Before the index, SQLite reports `SCAN orders_clean`. After `CREATE INDEX idx_orders_cluster ON orders_clean(cluster)`, the plan reports `SEARCH orders_clean USING COVERING INDEX idx_orders_cluster (cluster=?)`.

The index lets SQLite find matching cluster entries through the index rather than scanning every table row for this filter. The query result does not change; only the access path changes. The trade-off is additional disk space and extra work when rows are inserted, updated or deleted because the index must also be maintained.

**Actual query-plan output:**

```text
E3 X2 QUERY PLAN
 id  parent  notused            detail
  3       0        0 SCAN orders_clean
After index:
 id  parent  notused                                                                  detail
  3       0        0 SEARCH orders_clean USING COVERING INDEX idx_orders_cluster (cluster=?)
```

## E4. AI-use log and validation note

AI assistance was used to scaffold the scripts, structure the written analysis and check the assignment coverage. All dataset figures below were generated by running the supplied deterministic generator and local Python/SQLite code; the written interpretation was checked against those outputs.

| Tool | Task | Prompt summary | What it got wrong | What was changed |
|---|---|---|---|---|
| ChatGPT | Project structure and code drafting | Build a reproducible pandas/SQLite SLA diagnostic | Initial draft needed stronger end-to-end execution checks and complete evidence outputs | Ran scripts in order, checked row checkpoints, tested SQL files, and replaced draft figures with actual run results |

**Validation note**

- **Sources:** Assignment brief, unchanged supplied generator, generated CSVs and local SQLite database.
- **AI Usage:** Used for code scaffolding and written structure; no AI-generated metric was accepted without execution.
- **Manual Checks:** Re-ran generator, cleaning, pipeline and analysis; confirmed all six row-count checkpoints; executed each SQL file; compared SQL and pandas baseline values.
- **Changes Made:** Corrected the draft claims using actual outputs, included the exact 10-minute boundary, and labelled causes as hypotheses.
- **Analysis Limits:** Synthetic data; no rider, staffing, weather, traffic or customer satisfaction fields; segment associations do not prove causes.

## E5. Engineering and documentation quality

- README answers are labelled A1 through E5 and appear in assignment order.
- Required files are present: `make_data.py`, `clean.py`, `pipeline.py`, `analysis.py`, `sql/` and `dashboard_spec.md`.
- Verified clean-checkout run order: `make_data.py` → `clean.py` → `pipeline.py` → `analysis.py`, with no edits between runs.
- Every SQL file begins with a comment stating the question it answers.
- No credentials, secrets, unrelated files or unused code are included.

**Submission reminder:** Create one public GitHub repository, keep all files on branch `main`, and submit only the repository link pointing to `main`.
