
# Who Should We Save? A Churn Retention Budget Optimizer

> Most churn projects stop at "here is who will leave." This one answers the question a manager actually has:
> **With a fixed budget, which customers should we contact, what should we offer them, and what is the expected return?**

**Tools:** Python · MySQL · Excel · Power BI  
**Dataset:** IBM Telco Customer Churn sample dataset (7,043 customers, USD)

---

## The result in one table

Customers are ranked by expected net benefit. The optimizer selects profitable customers until the available budget is exhausted.

| Budget | Customers targeted | Expected gross profit saved | Net benefit | Return per $1 |
|---:|---:|---:|---:|---:|
| $5,000 | 142 | $23,711 | $18,741 | 3.8x |
| $10,000 | 285 | $45,032 | $35,057 | 3.5x |
| **$25,000** | **704** | **$99,069** | **$74,089** | **3.0x** |
| $50,000 | 1,345 | $166,729 | $116,764 | 2.3x |
| $75,000 | 2,081 | $218,963 | $143,978 | 1.9x |
| $92,140 (all profitable) | 3,761 | $246,681 | $154,541 | 1.7x |

![Budget scenarios](reports/figures/04_budget_scenarios.png)

**Spending smart beats spending evenly.** At approximately the same $69,900 spend, prioritising customers and matching offers generates about **$140k in net benefit**, compared with about **$110k** when one offer is sent to every high-risk customer — an improvement of approximately **28%**. This result depends on the assumed offer save rates.

**Churn risk is concentrated.** The 1,282 customers classified as both High-risk and High-value (18% of the customer base) account for **53% of the $1.0M in expected 12-month gross profit at risk**. The top 20% of customers by expected loss account for **58%**.

---

## What I found

Analysis from `sql/02_analysis_queries.sql`:

1. **Contract type is the biggest lever.** Month-to-month customers churn at **42.7%**, compared with 11.3% for one-year contracts and 2.8% for two-year contracts. Month-to-month customers represent 55% of the customer base but **89% of all churners**.

   ![Churn by contract](reports/figures/01_churn_by_contract.png)

2. **Churn is an early-life problem.** 20% of all churners leave in their first month and **55% within the first 12 months**. Customers in their first year churn at 47%, compared with 9.5% for customers with more than four years of tenure.

   ![Tenure curve](reports/figures/02_tenure_curve.png)

3. **One customer segment stands out.** Month-to-month customers with fiber optic internet and no tech support total 1,796 customers, with a churn rate of **57.5% — 2.2x the overall average**. For this segment, the churn rate drops to 38.9% among customers with tech support.

4. **The model provides a reasonable basis for expected-value calculations.** The hold-out ROC-AUC is 0.84. Predicted churn rates are also close to observed churn rates across the three risk tiers:

   | Risk tier | Predicted churn | Actual churn |
   |---|---:|---:|
   | High | 65.2% | 65.1% |
   | Medium | 36.5% | 35.5% |
   | Low | 8.4% | 8.8% |

   ![Model calibration](reports/figures/05_model_calibration.png)

---

## How it works

```text
Raw CSV ──► Python ──► MySQL ──► Excel ──► Power BI
             │           │         │          │
          Clean,      Store,    Interactive  Interactive
          model,      join,     budget &     dashboard
          score       rank      scenarios
```

| Tool | Role in the project |
|---|---|
| **Python** | Cleans the data, handles 11 blank `TotalCharges` values, builds a logistic regression churn model, generates out-of-sample customer scores, calculates customer value, assigns offers, loads MySQL, exports CSVs, and generates the Excel workbook and charts. |
| **MySQL** | Four normalised tables with keys and checks, five reporting views, 15 business analysis queries using CTEs and window functions (`RANK`, `ROW_NUMBER`, `NTILE`, running `SUM`), and a budget optimiser implemented in SQL. |
| **Excel** | A live-formula budget simulator with 40,000+ formulas. Users can change the budget, gross margin, offer costs, and assumed save rates. Includes a scenario table, sensitivity analysis, and a cross-check against SQL results. |
| **Power BI** | Five-page dashboard build assets: CSV data, DAX measures, Power Query code, theme, and a page-by-page build guide. The `.pbix` report must be built and saved using Power BI Desktop. |

### The logic in four lines

```text
12-month value                  = monthly bill × gross margin (60%) × 12
Expected gross profit saved     = churn probability × offer save rate × 12-month value
Net benefit                     = expected gross profit saved − offer cost
Priority                        = rank by net benefit and allocate budget down the list
```

Each customer is assigned the **eligible offer with the highest expected net benefit**. Offer selection is based on eligibility rules and estimated economics.

| Churn driver | Offer | Cost | Assumed save rate |
|---|---|---:|---:|
| No tech support or security | Free Tech Support + Security (6 months) | $30 | 25% |
| Short tenure on month-to-month | 1-Year Contract with 10% Discount | $45 | 30% |
| High monthly bill (≥ $80) | Price Lock + Loyalty Discount | $35 | 30% |
| Pays by electronic check | Autopay Switch Credit | $10 | 15% |
| General risk | Courtesy Check-in Call | $5 | 8% |

---

## Project structure

```text
telco-churn-retention-optimizer/
│
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
├── run_pipeline.sh
├── run_pipeline.bat
│
├── data/
│   ├── raw/                         Original IBM Telco CSV (excluded from Git)
│   └── processed/                   Cleaned data, scores, offers and metrics (excluded)
│
├── python/
│   ├── config.py                    Paths, assumptions and database settings
│   ├── 01_clean_and_model.py        Clean → model → value → segment → offer
│   ├── 02_load_to_mysql.py          Create schema, load tables and create views
│   ├── 03_export_for_powerbi.py     Export reporting views to CSV
│   ├── 04_build_excel_workbook.py   Generate the Excel simulator
│   └── 05_make_charts.py            Generate report charts
│
├── sql/
│   ├── 01_schema.sql                Database and four tables
│   ├── 02_analysis_queries.sql      15 business analysis queries
│   └── 03_views.sql                 Five reporting views
│
├── excel/
│   └── Retention_Budget_Optimizer.xlsx
│
├── powerbi/
│   ├── data/                        CSV files used by the report
│   ├── queries.pq                   Power Query load code
│   ├── measures.dax                 DAX measures
│   └── theme.json                   Dashboard theme
│
├── reports/
│   └── figures/                     Generated PNG charts
│
└── docs/
    ├── business_brief.md             One-page retention manager brief
    ├── data_dictionary.md
    ├── powerbi_build_guide.md
    └── portfolio_kit.md             LinkedIn post and interview talking points
```

---

## How to run it

**Requirements:** Python 3.10+, MySQL 8.0+ (MySQL Workbench optional), Microsoft Excel, and Power BI Desktop (Windows).

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure MySQL credentials

Refer to `.env.example` for the required database settings.

The scripts read database credentials from environment variables.

**Windows PowerShell:**

```powershell
$env:DB_USER="root"
$env:DB_PASSWORD="your_password"
```

**macOS / Linux:**

```bash
export DB_USER=root
export DB_PASSWORD=your_password
```

### 3. Run the pipeline

Execute the scripts in this order:

```bash
python python/01_clean_and_model.py
python python/02_load_to_mysql.py
python python/03_export_for_powerbi.py
python python/04_build_excel_workbook.py
python python/05_make_charts.py
```

Alternatively, run `run_pipeline.bat` on Windows or `run_pipeline.sh` on macOS/Linux.

**Important:** The database schema script drops and recreates the project's tables and views. Run the pipeline against a fresh project database or when you intentionally want to rebuild it.

### 4. Explore the outputs

- **MySQL:** Open `sql/02_analysis_queries.sql` in MySQL Workbench and execute the business analysis queries.
- **Excel:** Open `excel/Retention_Budget_Optimizer.xlsx` and change the yellow input cells on the `Assumptions` sheet.
- **Power BI:** Follow `docs/powerbi_build_guide.md` to build the five-page dashboard.

> **Note on the Power BI file:** The `.pbix` report itself is not included. It must be built and saved using Power BI Desktop. The project provides the supporting CSV data, Power Query code, DAX measures, theme, page-by-page guide, and validation checklist. Save the completed report as `powerbi/Retention_Optimizer.pbix`.

---

## Assumptions

These are **assumptions, not observed campaign results**. They are maintained in `python/config.py` and mirrored in the Excel `Assumptions` sheet so they can be adjusted.

- **Offer costs and save rates are estimates.** The dataset contains no historical retention campaign results, so actual offer effectiveness cannot be established from this data. The Excel workbook calculates a break-even multiplier. At a $25,000 budget, the offers could perform at approximately **0.25x** their assumed save rates before the campaign becomes unprofitable under the model's assumptions. Treat the dollar figures as a decision-making framework to validate through a controlled A/B test, not as a business forecast.
- **Offer selection depends on assumed save rates.** Price Lock currently produces the highest expected benefit because it has an assumed 30% save rate and a $35 cost. Different assumptions may change the offer ranking. This is also why 670 of the 704 customers in the $25k plan receive that offer.
- **Gross margin is assumed to be 60%.** Customer value is estimated over a 12-month horizon. Both inputs are adjustable.
- **Currency is US dollars**, consistent with the dataset's assumed context.

---

## Limitations

- **Single snapshot, no sign-up dates:** True dated cohort retention curves cannot be calculated. Tenure bands are used as a proxy for customer age. The churn label represents customers who left during the dataset's most recent observation period.
- **Sample data:** IBM publishes this dataset for a fictional telecom provider. It is useful for demonstrating the approach, but the results do not represent a real company's performance.
- **Correlation, not causation:** The model estimates which customers are likely to churn. It cannot establish that a retention offer will prevent churn. Only a properly designed experiment can measure the causal impact of an offer.
- **Rule-based offer assignment:** Offers are assigned using eligibility rules and expected net benefit, not historical campaign outcomes. Changing offer costs in Excel re-ranks customers but does not reassign their offers.
- **Model choice:** Logistic regression was selected for interpretability. The model achieved a hold-out ROC-AUC of 0.84, with 64% precision and 55% recall at a 0.5 classification threshold. A gradient-boosted model could potentially improve predictive performance but was not included.
- **Database testing:** SQL was developed and executed on MariaDB 10.11, which is compatible with the MySQL syntax used in this project. The scripts are written for MySQL 8.0+.
- **Excel and SQL reconciliation:** Results matched at the $25k budget and differed by approximately $10 at other budget levels because SQL rounds values per row.

---

## Future improvements

1. Run a pilot by randomly splitting the top 1,000 customers into offer and no-offer groups to measure actual save rates, then update the assumptions in `config.py`.
2. Replace rule-based offer assignment with an uplift model that estimates the incremental impact of each offer.
3. Add dated billing and customer interaction history to build true monthly cohort retention curves.

---

*Dataset: IBM Telco Customer Churn sample data (`telco-customer-churn-on-icp4d`), published through IBM Cloud Pak for Data samples.*
