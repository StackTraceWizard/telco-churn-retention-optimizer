
# Retention Budget Brief

**To:** Head of Customer Retention  
**From:** Data Analytics  
**Subject:** Where to spend the retention budget and what to expect in return

## Recommendation

Stop sending retention offers to every customer who appears at risk. Rank customers by **expected net benefit** and work down the list until the budget is used.

Based on our 7,043-customer sample:

- **A $25,000 budget targets 704 customers and is expected to generate about $99,000 in 12-month gross profit saved, producing a net benefit of about $74,000 (3.0x net benefit per dollar spent).**
- The first dollars work hardest: net benefit per dollar spent falls from 3.8x at $5,000 to 1.7x when every profitable customer is targeted (3,761 customers).
- At the same spend as a blanket campaign targeting every high-risk customer, the ranked list is expected to generate about **28% more net benefit** ($140k vs. $110k).

## Why these customers

| Finding | Number |
|---|---:|
| Overall churn rate | 26.5% (1,869 of 7,043) |
| Month-to-month churn rate / two-year contract churn rate | 42.7% / 2.8% |
| Share of all churners on month-to-month plans | 89% |
| Churners lost within the first 12 months | 55% |
| Month-to-month + fiber + no tech support | 57.5% churn (2.2x average) |
| Gross profit at risk among High-risk / High-value customers | 53% of $1.0M |

The churn model has a hold-out ROC-AUC of 0.84. Its predicted churn rates also align reasonably well with observed rates across risk tiers. This supports using its probabilities for prioritisation, but the financial estimates still depend on the assumed gross margin and retention save rates.

## Which offer for whom

| If the customer... | Offer | Cost |
|---|---|---:|
| Has no tech support or security | Free tech support + security, 6 months | $30 |
| Is new and on month-to-month | 1-year contract at 10% off | $45 |
| Pays $80+ a month | Price lock + loyalty discount | $35 |
| Pays by electronic check | Autopay switch credit | $10 |
| Meets none of the above conditions | Courtesy check-in call | $5 |

## What to be careful about

1. **Offer save rates are assumptions.** We have no historical campaign data. The break-even test indicates that the $25,000 plan remains profitable if offers achieve only about a quarter of their assumed save rates. The financial forecast is still dependent on these assumptions.
2. **Run a pilot first.** Randomly hold out half of the top 1,000 priority customers from receiving an offer. Compare churn between the offered and holdout groups to estimate the actual retention impact.
3. **The data is a one-month snapshot** of a sample telecom dataset representing a fictional provider. The method can be applied elsewhere, but the figures must be recalculated using the organisation's own customer data.

## Next steps

1. Approve a pilot targeting the top 1,000 priority customers.
2. Replace assumed save rates with pilot results in `python/config.py` or the Excel `Assumptions` sheet.
3. Re-rank customers and allocate the remaining budget.

*Financial assumption: 12-month customer value is estimated using monthly charges × 60% gross margin × 12 months. Expected gross profit saved also uses assumed offer save rates.*

*Tools: Python (model), MySQL (analysis), Excel (budget simulator), Power BI (dashboard).*
