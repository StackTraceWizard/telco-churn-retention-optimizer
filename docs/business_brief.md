# Retention Budget Brief

**To:** Head of Customer Retention  
**From:** Data Analytics  
**Subject:** Where to spend the retention budget, and what to expect back

## Recommendation

Stop sending retention offers to everyone who looks at risk. Rank customers by **expected net benefit**
and work down the list until the budget runs out. On our 7,043-customer sample:

- **A $25,000 budget reaches 704 customers and is expected to save about $99,000 of 12-month margin,
  a net gain of about $74,000 (3.0x per dollar).**
- The first dollars work hardest: return per dollar falls from 3.8x at $5,000 to 1.7x when every
  profitable customer is targeted ($92,140 for 3,761 customers).
- At the same spend as a blanket "one offer to every high-risk customer" campaign, the ranked list
  is expected to earn about **28% more net benefit** ($140k vs $110k).

## Why these customers

| Finding | Number |
|---|---:|
| Overall churn rate | 26.5% (1,869 of 7,043) |
| Month-to-month churn rate / two-year | 42.7% / 2.8% |
| Share of all churners on month-to-month plans | 89% |
| Churners lost within the first 12 months | 55% |
| Month-to-month + fiber + no tech support | 57.5% churn (2.2x average) |
| Revenue at risk sitting in High-risk / High-value customers | 53% of $1.0M |

The model that scores each customer has a hold-out ROC-AUC of 0.84, and its predicted churn rates match
actual rates in every risk tier, so the dollar estimates are built on trustworthy probabilities.

## Which offer for whom

| If the customer... | Offer | Cost |
|---|---|---:|
| has no tech support or security | Free tech support + security, 6 months | $30 |
| is new and on month-to-month | 1-year contract at 10% off | $45 |
| pays $80+ a month | Price lock + loyalty discount | $35 |
| pays by electronic check | Autopay switch credit | $10 |
| none of the above | Courtesy check-in call | $5 |

## What to be careful about

1. **Offer save rates are assumptions.** We have no past campaign data. The break-even test says the
   $25,000 plan still pays back if offers work at only a **quarter** of the assumed rates, but the
   dollar forecast itself is only as good as those inputs.
2. **Run a pilot first.** Randomly hold out half of the top 1,000 customers from receiving an offer.
   The difference in churn between the two groups is the real save rate.
3. **The data is a one-month snapshot** of a sample (fictional) telecom. The method transfers; the
   exact figures should be re-run on our own customer file.

## Next steps

1. Approve a pilot on the top 1,000 priority customers.
2. Replace the assumed save rates with the pilot results (one edit in `python/config.py` or the Excel `Assumptions` sheet).
3. Re-rank and release the remaining budget.

*Tools: Python (model), MySQL (analysis), Excel (budget simulator), Power BI (dashboard).*
