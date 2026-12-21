# Power BI Build Guide

Everything the report needs is already prepared in `powerbi/`:

| File | What it is |
|---|---|
| `powerbi/data/*.csv` | The 7 tables, exported from the MySQL views |
| `powerbi/queries.pq` | Power Query (M) code to load them, with the right data types |
| `powerbi/measures.dax` | All DAX measures, ready to paste |
| `powerbi/theme.json` | Colour theme (navy, teal, orange) |

Plan on about **60 to 90 minutes** the first time. Save the finished file as
`powerbi/Retention_Optimizer.pbix`.

---

## Step 1. Load the data (10 min)

1. Open Power BI Desktop.
2. **Home > Transform data**. In Power Query Editor choose **Manage parameters > New parameter**:
   name `DataFolder`, type Text, value = full path to the `powerbi\data\` folder, **ending with a backslash**.
3. For each table, **New Source > Blank Query > Advanced Editor**, paste the matching block from
   `powerbi/queries.pq` (Option A), and rename the query to the name in the comment
   (`customer_360`, `segment_summary`, `tenure_curve`, `risk_value_matrix`,
   `offer_summary`, `model_calibration`, `model_coefficients`).
4. **Close & Apply**.

*Prefer live data?* Use Option B in `queries.pq` (needs the free MySQL Connector/NET driver) and
connect directly to the `vw_*` views.

**No relationships are needed.** Each table is a ready-made summary or the main fact table.
Visuals that must react to slicers use `customer_360` + measures. The summary tables are used for
fixed "whole company" visuals. (Power BI may auto-detect relationships; delete any it creates.)

## Step 2. Model clean-up (5 min)

- `customer_360[tenure_band]`: **Column tools > Sort by column > tenure_band_order**
- `customer_360[risk_tier]`: add a sort column or just sort the visual manually (High, Medium, Low)
- Formats: `churn_probability` and `offer_save_rate` as %, money columns as `$#,##0`
- Hide helper columns you will not drag onto visuals (`tenure_band_order`, `cumulative_offer_cost`, etc.)
- **View > Themes > Browse for themes** and pick `powerbi/theme.json`

## Step 3. Create the measures (10 min)

1. **Modeling > New parameter > Numeric range**: Name `Budget`, min 5000, max 100000,
   increment 5000, default 25000, **Add slicer to this page: on**. This creates the `Budget` table
   and the `Budget Value` measure.
2. Create a blank table to hold measures: **Home > Enter data**, name it `_Measures`, load it.
3. For each measure in `powerbi/measures.dax` (sections 2 to 5): **New measure**, paste, then move it
   into `_Measures` using the Home table dropdown.

## Step 4. Build the pages

Canvas: 16:9. Page background is set by the theme. Put the **title** top-left on every page and
use the same three slicers (Contract, Internet service, Tenure band) on pages 1 to 3 (sync them
via **View > Sync slicers**).

### Page 1: Executive Overview
*Question it answers: how big is the churn problem?*

| Visual | Fields |
|---|---|
| 4 cards | `Customers`, `Churn Rate %`, `Monthly Revenue Lost to Churn`, `Revenue at Risk (12m)` |
| Clustered bar | Axis `contract`, Values `Churn Rate %`. Add a constant line at `Overall Churn Rate %` |
| Line chart | From `tenure_curve`: X `tenure_months`, Y `cumulative_pct_of_all_churners`. Title: "Half of all churn happens in year one" |
| Slicers | `contract`, `internet_service`, `tenure_band` |

*Tip:* turn off the slicers' effect on the `tenure_curve` line (**Format > Edit interactions**),
because that table has no relationship to the slicer fields.

### Page 2: Why Customers Leave
*Question: which groups are most at risk?*

| Visual | Fields |
|---|---|
| Bar chart (sorted descending) | From `segment_summary`: Axis `dimension_value`, Values `churn_lift_vs_overall`, Legend `dimension`. Visual filter: `customers` >= 200 |
| Matrix (heat map) | Rows `contract` then `internet_service`, Columns `tech_support`, Values `Churn Rate %`. **Conditional formatting > Background colour** on values (white to orange) |
| Column chart | Axis `tenure_band` (sorted by order), Values `Churn Rate %` |
| Key influencers (Analyze tab) | Analyze `churn_status` = Churned. Explain by `contract`, `tenure_months`, `internet_service`, `tech_support`, `payment_method`, `monthly_charges` |

**Headline to put in the title:** "Month-to-month fiber customers without tech support churn at 57%, over 2x the average."

### Page 3: Risk x Value
*Question: where is the money at risk?*

| Visual | Fields |
|---|---|
| Matrix | Rows `risk_tier`, Columns `value_tier`, Values `Customers` and `Revenue at Risk (12m)`; conditional formatting colour scale |
| Scatter | X `churn_probability`, Y `value_12m`, Legend `risk_tier`, Details `customer_id`. Add reference lines at 0.5 (X) and median value (Y). Top right = act first |
| Bar chart | From `offer_summary`: Axis `offer_name`, Values `net_benefit`; tooltip `roi_per_dollar` and `customers_targeted` |

### Page 4: Retention Action Plan (the money page)
*Question: with budget X, who do we call and what do we offer?*

| Visual | Fields |
|---|---|
| **Budget slider** | The What-if slicer created in Step 3 |
| 5 cards | `Targeted Customers`, `Campaign Spend`, `Expected Revenue Saved`, `Net Benefit`, `Return per $1` |
| Text card | Measure `Insight Text` (updates as the slider moves) |
| Column chart | Axis `offer_name`, Values `Campaign Spend` and `Expected Revenue Saved` |
| **Target table** | Columns `priority_rank`, `customer_id`, `contract`, `tenure_months`, `monthly_charges`, `churn_probability`, `offer_name`, `net_benefit`, measure `Is Targeted`. **Visual filter: `Is Targeted` is Yes**. Sort by `priority_rank` ascending |
| Card | `Break-even Save Rate Multiplier`, subtitle "offers can work this fraction as well as assumed and the campaign still breaks even" |

### Page 5: Model Trust
*Question: can we believe the numbers?*

| Visual | Fields |
|---|---|
| Card | `Model AUC (hold-out)` |
| Line chart | From `model_calibration`: X `decile`, Y `avg_predicted` and `actual_churn_rate`. The two lines should hug each other |
| Bar chart | From `model_coefficients`: Axis `feature` (top 10 by absolute `coefficient`), Values `coefficient` |
| Text box | Limitations: save rates are assumptions; one-month snapshot; correlation is not causation |

---

## Step 5. Validate against SQL and Excel (important)

A dashboard is only as good as its numbers. Check these. If any differs, a measure or filter is wrong.

| Check | Expected | Where it comes from |
|---|---|---|
| Customers | 7,043 | MySQL Q1 |
| Churn Rate % | 26.54% | MySQL Q1 |
| Month-to-month churn rate | 42.71% | MySQL Q2 |
| Revenue at Risk (12m) | about $1,003,000 | Excel `Segment_Analysis` I18 |
| Slider at $25,000: Targeted Customers | 704 | MySQL Q12 / Excel `Budget_Simulator` |
| Slider at $25,000: Campaign Spend | about $24,980 | same |
| Slider at $25,000: Net Benefit | about $74,089 | same |

## Step 6. Publish and share

- **Screenshots or a 60-second screen recording** of the four main pages are the most reliable way to show it on GitHub and LinkedIn.
- **Publish to web** makes the report public to anyone with the link. This project uses a public sample dataset, so that is acceptable here, but never use it for real company data.
- Save a PDF export of the report into `reports/` for the repo.
