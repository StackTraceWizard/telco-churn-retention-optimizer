# Telco Customer Churn Analysis & Retention Budget Optimizer

A Data Analytics project focused on understanding customer churn and exploring how a telecom company could prioritise customers for retention offers.

I worked on this project to apply Python, SQL, Excel, and Power BI to a practical business problem. The project covers data cleaning, exploratory analysis, churn prediction, customer segmentation, and budget-based retention analysis.

**Tools used:** Python, MySQL, Excel, Power BI

**Dataset:** IBM Telco Customer Churn dataset (7,043 customer records)

---

## Project Overview

Customer churn is a common problem for telecom companies. Losing customers can affect revenue, so identifying customers who are likely to leave can help businesses plan their retention strategies.

In this project, I explored the following questions:

- Which customer groups have higher churn rates?
- Does customer tenure or contract type affect churn?
- Can a machine learning model estimate the likelihood of a customer leaving?
- How can customers be prioritised when the retention budget is limited?
- How do different offer costs and save-rate assumptions affect the expected results?

## Key Findings

Some of the main findings from my analysis:

| Finding | Result |
|---|---:|
| Overall customer churn rate | 26.5% |
| Month-to-month customer churn | 42.7% |
| One-year contract churn | 11.3% |
| Two-year contract churn | 2.8% |
| Churn among customers with less than one year of tenure | 47% |
| Churn among fiber, month-to-month customers without tech support | 57.5% |

### 1. Contract type and churn

Month-to-month customers have a considerably higher churn rate than customers with longer contracts. They account for 89% of all churners in the dataset.

![Churn by contract](reports/figures/01_churn_by_contract.png)

### 2. Customer tenure

A large proportion of churn happens during the first year. Approximately 55% of churners leave within their first 12 months.

![Tenure curve](reports/figures/02_tenure_curve.png)

### 3. Customer risk and value

I also analysed customer churn risk alongside estimated customer value. The high-risk and high-value segment contains 1,282 customers and accounts for 53% of the estimated $1 million in 12-month gross profit at risk.

![Risk value matrix](reports/figures/03_risk_value_matrix.png)

### 4. Churn prediction model

I used Logistic Regression to predict customer churn probability.

The model achieved a ROC-AUC score of approximately **0.84** on the hold-out dataset.

| Metric | Result |
|---|---:|
| ROC-AUC | 0.84 |
| Precision | 64% |
| Recall | 55% |

The predicted churn probabilities were also reasonably close to the observed churn rates across the three risk groups.

![Model calibration](reports/figures/05_model_calibration.png)

---

## Retention Budget Analysis

One of the main parts of this project was building a budget-based retention optimizer.

Instead of selecting customers only by their churn probability, I ranked them using estimated net benefit.

The calculation uses:

- 12-month customer value = Monthly charges × 60% assumed gross margin × 12
- Expected gross profit saved = Churn probability × Assumed offer save rate × 12-month customer value
- Net benefit = Expected gross profit saved − Offer cost

I used different offer costs and assumed save rates to compare possible retention strategies.

### Budget scenario results

| Budget | Customers targeted | Expected gross profit saved | Net benefit |
|---:|---:|---:|---:|
| $5,000 | 142 | $23,711 | $18,741 |
| $10,000 | 285 | $45,032 | $35,057 |
| $25,000 | 704 | $99,069 | $74,089 |
| $50,000 | 1,345 | $166,729 | $116,764 |
| $75,000 | 2,081 | $218,963 | $143,978 |

![Budget scenarios](reports/figures/04_budget_scenarios.png)

At a $25,000 budget, the model selects 704 customers for retention offers.

These are estimated results based on assumed gross margin, offer costs, and offer save rates. They are not actual campaign results.

---

## Project Workflow

I divided the project into different stages using the tools below.

| Tool | Work completed |
|---|---|
| Python | Data cleaning, exploratory analysis, Logistic Regression, churn scoring, customer segmentation, and chart generation |
| MySQL | Database creation, data storage, joins, CTEs, window functions, analysis queries, and views |
| Excel | Budget simulator, offer assumptions, scenario analysis, and financial calculations |
| Power BI | Dashboard data, Power Query transformations, DAX measures, and report theme |

### Workflow

```text
IBM Telco Dataset
        |
        v
Python - Cleaning and Analysis
        |
        v
Logistic Regression Model
        |
        v
MySQL - Database and SQL Analysis
        |
        v
Excel - Retention Budget Analysis
        |
        v
Power BI - Dashboard Assets
```

---

## Project Structure

```text
telco-churn-retention-optimizer/
│
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
├── run_pipeline.bat
├── run_pipeline.sh
│
├── python/
│   ├── config.py
│   ├── 01_clean_and_model.py
│   ├── 02_load_to_mysql.py
│   ├── 03_export_for_powerbi.py
│   ├── 04_build_excel_workbook.py
│   └── 05_make_charts.py
│
├── sql/
│   ├── 01_schema.sql
│   ├── 02_analysis_queries.sql
│   └── 03_views.sql
│
├── excel/
│   └── Retention_Budget_Optimizer.xlsx
│
├── powerbi/
│   ├── data/
│   ├── measures.dax
│   ├── queries.pq
│   └── theme.json
│
└── reports/
    └── figures/
```

## How to Run the Project

### Requirements

- Python 3.10 or above
- MySQL 8.0+
- Microsoft Excel
- Power BI Desktop (Windows)

### 1. Clone the repository

```bash
git clone https://github.com/StackTraceWizard/telco-churn-retention-optimizer.git
cd telco-churn-retention-optimizer
```

### 2. Install Python packages

```bash
pip install -r requirements.txt
```

### 3. Prepare database credentials

Refer to `.env.example` for the required database settings.

Set your MySQL credentials as environment variables.

**Windows PowerShell:**

```powershell
$env:DB_USER="root"
$env:DB_PASSWORD="your_password"
```

### 4. Run the Python scripts

Run the scripts in the following order:

```bash
python python/01_clean_and_model.py
python python/02_load_to_mysql.py
python python/03_export_for_powerbi.py
python python/04_build_excel_workbook.py
python python/05_make_charts.py
```

You can also use `run_pipeline.bat` on Windows or `run_pipeline.sh` on macOS/Linux.

**Note:** The database schema script drops and recreates the project's tables and views. Use a dedicated project database.

### 5. Explore the outputs

- Run the SQL queries in MySQL Workbench.
- Open the Excel workbook and experiment with the budget and offer assumptions.
- Use the Power BI CSV files, Power Query code, DAX measures, and theme to build the dashboard in Power BI Desktop.

The Power BI `.pbix` file is not included in this repository.

---

## Assumptions and Limitations

A few important points about this project:

- The dataset is a sample dataset published by IBM for a fictional telecom provider.
- The dataset does not contain historical retention campaign results.
- Offer costs and save rates are assumptions used for the budget analysis.
- The gross margin is assumed to be 60%.
- The churn model identifies customers with a higher likelihood of leaving, but it cannot prove that a retention offer will prevent churn.
- The dataset is a single snapshot, so true monthly cohort retention analysis is not possible.
- The model uses Logistic Regression for interpretability. Other algorithms could be explored in future work.

The financial calculations should be treated as estimates for comparing scenarios, not as guaranteed business outcomes.

## What I Learned

Through this project, I got practical experience with:

- Cleaning and preparing real-world-style datasets using Python.
- Writing SQL queries using joins, CTEs, and window functions.
- Applying Logistic Regression to a classification problem.
- Understanding churn patterns and customer segmentation.
- Using Excel formulas for budget and scenario analysis.
- Preparing Power BI data, DAX measures, and Power Query transformations.
- Connecting analytical findings to a business problem.

## Future Improvements

- Experiment with additional machine learning algorithms.
- Explore more advanced customer segmentation techniques.
- Use actual retention campaign data to estimate offer effectiveness.
- Build and publish the complete Power BI dashboard.
- Explore uplift modelling to estimate which customers are most likely to respond to different offers.

---

**Dataset source:** IBM Telco Customer Churn sample dataset (`telco-customer-churn-on-icp4d`), published through IBM Cloud Pak for Data samples.