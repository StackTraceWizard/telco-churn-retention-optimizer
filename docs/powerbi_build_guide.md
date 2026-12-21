
# Power BI Build Guide

Everything the report needs is prepared in `powerbi/`:

| File | What it contains |
|---|---|
| `powerbi/data/*.csv` | Seven exported data tables |
| `powerbi/queries.pq` | Power Query code and data types |
| `powerbi/measures.dax` | DAX measures |
| `powerbi/theme.json` | Navy, teal and orange theme |

Allow about **60–90 minutes** for the first build. Save the finished file as
`powerbi/Retention_Optimizer.pbix`.

---

## Step 1. Load the data (10 min)

1. Open Power BI Desktop.
2. Go to **Home > Transform data**. In Power Query Editor, choose **Manage parameters > New parameter**:
   - Name: `DataFolder`
   - Type: Text
   - Value: Full path to the `powerbi\data\` folder, ending with a backslash.
3. For each table, choose **New Source > Blank Query > Advanced Editor**. Paste the matching block from `powerbi/queries.pq` (Option A) and rename the query:
   `customer_360`, `segment_summary`, `tenure_curve`, `risk_value_matrix`,
   `offer_summary`, `model_calibration`, `model_coefficients`.
4. Choose **Close & Apply**.

For live data, use Option B in `queries.pq`. It requires the free MySQL Connector/NET driver.

**Relationships:** No relationships are required. Each table is a ready-made summary or the main fact table. Visuals that respond to slicers use `customer_360` and its measures. Summary tables are used for fixed company-wide visuals. Delete any relationships Power BI creates automatically.

## Step 2. Model clean-up (5 min)

- `customer_360[tenure_band]`: **Column tools > Sort by column > tenure_band_order**.
- `customer_360[risk_tier]`: sort High, Medium, Low.
- Format `churn_probability` and `offer_save_rate` as percentages.
- Format monetary columns as `$#,##0`.
- Hide helper columns such as `tenure_band_order` and `cumulative_offer_cost`.
- Go to **View > Themes > Browse for themes** and select `powerbi/theme.json`.

## Step 3. Create the measures (10 min)

1. Go to **Modeling > New parameter > Numeric range**:
   - Name: `Budget`
   - Minimum: 5000
   - Maximum: 100000
   - Increment: 5000
   - Default: 25000
   - Add slicer to this page: On

   Power BI creates the `Budget` table and `Budget Value` measure.

2. Create a blank table to hold measures: **Home > Enter data**. Name it `_Measures` and load it.
3. Create each measure from sections 2–5 of `powerbi/measures.dax` using **New measure**. Move each into `_Measures` using the Home table dropdown.

## Step 4. Build the report pages

Use a 16:9 canvas. Put a title at the top-left of every page. Add the same three slicers (Contract, Internet service, Tenure band) to pages 1–3 and sync them through **View > Sync slicers**.

### Page 1: Executive Overview

*Question: How big is the churn problem?*

| Visual | Fields |
|---|---|
| Four cards | `Customers`, `Churn Rate %`, `Monthly Revenue Lost to Churn`, `Gross Profit at Risk (12m)` |
| Clustered bar | Axis: `contract`; Values: `Churn Rate %`. Add a constant line at `Overall Churn Rate %`. |
| Line chart | From `tenure_curve`: X: `tenure_months`; Y: `cumulative_pct_of_all_churners`. Title: "Half of all churn happens in year one". |
| Slicers | `contract`, `internet_service`, `tenure_band` |

**Tip:** Disable slicer interactions with the `tenure_curve` line through **Format > Edit interactions**, because that table has no relationship to the slicer fields.

### Page 2: Why Customers Leave

*Question: Which groups are most at risk?*

| Visual | Fields |
|---|---|
| Bar chart (descending) | From `segment_summary`: Axis: `dimension_value`; Values: `churn_lift_vs_overall`; Legend: `dimension`. Visual filter: `customers` >= 200. |
| Matrix (heat map) | Rows: `contract`, then `internet_service`; Columns: `tech_support`; Values: `Churn Rate %`. Apply background colour conditional formatting. |
| Column chart | Axis: `tenure_band` (sorted by order); Values: `Churn Rate %`. |
| Key influencers | Analyze `churn_status` = Churned. Explain by `contract`, `tenure_months`, `internet_service`, `tech_support`, `payment_method`, `monthly_charges`. |

**Suggested headline:** "Month-to-month fiber customers without tech support churn at 57%, over 2x the average."

### Page 3: Risk x Value

*Question: Where is the gross profit at risk?*

| Visual | Fields |
|---|---|
| Matrix | Rows: `risk_tier`; Columns: `value_tier`; Values: `Customers` and `Gross Profit at Risk (12m)`. Apply conditional formatting. |
| Scatter | X: `churn_probability`; Y: `value_12m`; Legend: `risk_tier`; Details: `customer_id`. Add reference lines at 0.5 (X) and median value (Y). Top-right customers are the priority. |
| Bar chart | From `offer_summary`: Axis: `offer_name`; Values: `net_benefit`; Tooltips: `roi_per_dollar`, `customers_targeted`. |

### Page 4: Retention Action Plan

*Question: With budget X, who should we contact and what should we offer?*

| Visual | Fields |
|---|---|
| Budget slider | What-if slicer created in Step 3 |
| Five cards | `Targeted Customers`, `Campaign Spend`, `Expected Gross Profit Saved`, `Net Benefit`, `Return per $1` |
| Text card | `Insight Text` measure |
| Column chart | Axis: `offer_name`; Values: `Campaign Spend` and `Expected Gross Profit Saved` |
| Target table | `priority_rank`, `customer_id`, `contract`, `tenure_months`, `monthly_charges`, `churn_probability`, `offer_name`, `net_benefit`, `Is Targeted`. Filter `Is Targeted` to Yes and sort by `priority_rank` ascending. |
| Card | `Break-even Save Rate Multiplier`. Subtitle: "How much lower the assumed save rate can be before the campaign breaks even." |

### Page 5: Model Trust

*Question: Can we trust the estimates?*

| Visual | Fields |
|---|---|
| Card | `Model AUC (hold-out)` |
| Line chart | From `model_calibration`: X: `decile`; Y: `avg_predicted` and `actual_churn_rate`. |
| Bar chart | From `model_coefficients`: Axis: `feature` (top 10 by absolute `coefficient`); Values: `coefficient`. |
| Text box | Limitations: retention save rates are assumptions; one-month snapshot; correlation is not causation. |

---

## Step 5. Validate against SQL and Excel

Check these values after building the report. If they differ, investigate the measure or filter.

| Check | Expected | Source |
|---|---:|---|
| Customers | 7,043 | MySQL Q1 |
| Churn Rate % | 26.54% | MySQL Q1 |
| Month-to-month churn rate | 42.71% | MySQL Q2 |
| Gross Profit at Risk (12m) | About $1,003,000 | Excel `Segment_Analysis` I18 |
| Budget $25,000: Targeted Customers | 704 | MySQL Q12 / Excel `Budget_Simulator` |
| Budget $25,000: Campaign Spend | About $24,980 | Same |
| Budget $25,000: Net Benefit | About $74,089 | Same |

**Financial interpretation:** The 12-month value uses monthly charges multiplied by an assumed 60% gross margin and 12 months. Expected gross profit saved also uses assumed retention save rates. These are estimates, not observed savings.

## Step 6. Publish and share

- Capture screenshots or a 60-second screen recording of the report pages for GitHub and LinkedIn.
- **Publish to web** makes the report publicly accessible to anyone with the link. This project uses public sample data, but never use this option for confidential company data.
- Save a PDF export of the report in `reports/`.
