# Data Dictionary

## Source
`data/raw/Telco-Customer-Churn.csv`: IBM's sample Telco customer churn dataset. 7,043 rows, 21 columns, one row per customer. Currency: USD.

## Cleaning applied (python/01_clean_and_model.py)
| Issue | Fix |
|---|---|
| 11 blank `TotalCharges` | All 11 customers have `tenure = 0` (brand new, not yet billed), so set to 0 |
| Stray whitespace in text | Stripped |
| `Churn` as Yes/No | Converted to `churn_flag` 1/0 |
| Duplicate customers | Checked: none |
| Added | `tenure_band`, `num_addon_services` |

## MySQL tables

### customers
| Column | Meaning |
|---|---|
| customer_id (PK) | Unique customer code |
| gender, senior_citizen, partner, dependents | Demographics (`senior_citizen` is 1/0) |
| tenure_months | Months as a customer (0 to 72) |
| tenure_band | `0-12 mo`, `13-24 mo`, `25-48 mo`, `49-72 mo` |
| contract | Month-to-month, One year, Two year |
| paperless_billing, payment_method | Billing preferences |
| monthly_charges, total_charges | USD |
| churn_flag | 1 = left, 0 = stayed |

### services
`customer_id` (PK/FK) plus phone_service, multiple_lines, internet_service, online_security, online_backup, device_protection, tech_support, streaming_tv, streaming_movies, and `num_addon_services` (count of Yes across the six add-ons).

### customer_scores (from the Python model)
| Column | Meaning |
|---|---|
| churn_probability | Out-of-fold logistic regression probability (each customer scored by a model that did not train on them) |
| risk_tier | High ≥ 0.50, Medium ≥ 0.25, Low otherwise |
| value_12m | monthly_charges × 60% margin × 12 |
| value_tier | High if value_12m is at or above the median |
| segment | risk tier + value tier, e.g. "High Risk / High Value" |
| expected_loss_12m | churn_probability × value_12m |
| offer_id (FK) | Recommended offer |

### offers
| Column | Meaning |
|---|---|
| offer_id (PK), offer_name, driver | The offer and the churn reason it targets |
| cost_per_customer | USD, **assumption** |
| assumed_save_rate | Share of would-be churners kept, **assumption** |

## Views (what Power BI and Excel read)
| View | Grain | Purpose |
|---|---|---|
| vw_customer_360 | customer | Everything joined, plus `net_benefit`, `priority_rank`, `cumulative_offer_cost` |
| vw_segment_summary | dimension value | Churn rate and lift by contract, tenure, payment, internet, tech support, etc. |
| vw_tenure_curve | tenure month | Churn and running share of all churners |
| vw_risk_value_matrix | segment | Revenue at risk per quadrant |
| vw_offer_summary | offer | Cost, savings, ROI where the offer pays for itself |

Key formulas in `vw_customer_360`:
- `expected_revenue_saved = churn_probability × offer_save_rate × value_12m`
- `net_benefit = expected_revenue_saved − offer_cost`
- `priority_rank = ROW_NUMBER() OVER (ORDER BY net_benefit DESC)`
- `cumulative_offer_cost = running SUM(offer_cost) in priority order`. A customer fits the budget when this is at or below the budget and `net_benefit > 0`.

## Model files (data/processed/)
| File | Contents |
|---|---|
| model_metrics.json | Hold-out AUC, precision, recall, calibration by decile |
| model_coefficients.csv | Logistic regression coefficients and odds ratios |
