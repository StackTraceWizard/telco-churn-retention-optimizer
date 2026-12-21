# Portfolio Kit

## LinkedIn post (draft, edit to your voice)

**Most churn projects tell you who will leave. I wanted to answer a different question: who is worth saving?**

I built an end-to-end retention optimizer on 7,043 telecom customers using Python, MySQL, Excel and Power BI.

What I found:
- Month-to-month customers churn at 42.7%, two-year customers at 2.8%
- 55% of all churners leave in the first 12 months
- Customers who are both high-risk and high-value are 18% of the base but hold 53% of the revenue at risk

What I built:
- A churn model (AUC 0.84) with probabilities checked against actual outcomes
- A SQL ranking that scores every customer by expected net benefit of a retention offer
- An Excel simulator where a manager changes the budget and sees who gets targeted
- A Power BI dashboard with a budget slider

At a $25k budget, targeting the right 704 customers is expected to return about 3x per dollar, and about 28% more than sending one offer to every high-risk customer at the same spend.

The honest part: offer success rates are assumptions, so I added a break-even test showing how wrong they can be before the campaign loses money, and recommended a pilot to measure the real number.

Code and write-up on GitHub: [link]

#DataAnalytics #SQL #PowerBI #Python #CustomerRetention

---

## 60-second interview pitch

"Churn models tell you who is likely to leave, but a retention team has a budget, not unlimited offers. So I combined the churn probability with customer value and offer cost to get an expected net benefit per customer, ranked everyone in SQL, and let the budget decide the cutoff. I validated the model's probabilities against actual churn by decile, because the money maths multiplies by them. I was also upfront that save rates are assumptions, so I added a break-even sensitivity and a pilot plan."

## Questions you should be ready for

| Question | Short answer |
|---|---|
| Why logistic regression? | Explainable to a business audience, well calibrated here (predicted vs actual within about a point per tier), AUC 0.84. A boosted model might add accuracy but would be harder to explain. |
| How do you know the probabilities are reliable? | Out-of-fold scoring (nobody is scored by a model that saw them) plus a calibration table by decile. |
| Where did the save rates come from? | They are assumptions; the data has no campaign history. That is why there is a break-even multiplier and a pilot recommendation. |
| What would you do with real data? | A/B test the offers, then swap the measured save rates into `config.py`. |
| Which SQL features did you use? | CTEs, `ROW_NUMBER`, `RANK`, `NTILE`, running `SUM() OVER`, `PARTITION BY`, views, foreign keys and CHECK constraints. |
| What is the biggest limitation? | One snapshot with no sign-up dates, so tenure bands stand in for cohorts; and correlation is not causation. |
| What does Excel add if you have SQL and Power BI? | A place where a non-technical manager can change the assumptions and see the plan re-rank without touching code. |

## GitHub checklist
- [ ] Add screenshots of the Power BI pages to `reports/`
- [ ] Add the finished `Retention_Optimizer.pbix` to `powerbi/`
- [ ] Pin the repo and add the one-line description: "Churn retention budget optimizer: Python, MySQL, Excel, Power BI"
