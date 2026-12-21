
-- 02_analysis_queries.sql
-- Business analysis queries for the Telco Churn Retention Optimizer.
-- Run after loading the data and creating the reporting views.

USE churn_retention;

-- Q1. Overall customer and churn metrics.

SELECT
    COUNT(*) AS total_customers,
    SUM(churn_flag) AS churned_customers,
    ROUND(AVG(churn_flag) * 100, 2) AS churn_rate_pct,
    ROUND(SUM(monthly_charges), 2) AS total_monthly_charges,
    ROUND(
        SUM(CASE WHEN churn_flag = 1 THEN monthly_charges ELSE 0 END),
        2
    ) AS monthly_charges_from_churned_customers
FROM customers;


-- Q2. Churn by contract type and share of all churners.

SELECT
    contract,
    COUNT(*) AS customers,
    SUM(churn_flag) AS churners,
    ROUND(AVG(churn_flag) * 100, 2) AS churn_rate_pct,
    ROUND(
        100.0 * SUM(churn_flag) /
        NULLIF(SUM(SUM(churn_flag)) OVER (), 0),
        1
    ) AS pct_of_all_churners
FROM customers
GROUP BY contract
ORDER BY churn_rate_pct DESC;


-- Q3. Customer dimensions with the highest churn lift.

SELECT
    dimension,
    dimension_value,
    customers,
    churn_rate_pct,
    churn_lift_vs_overall,
    RANK() OVER (
        ORDER BY churn_lift_vs_overall DESC
    ) AS lift_rank
FROM vw_segment_summary
WHERE customers >= 200
ORDER BY lift_rank
LIMIT 10;


-- Q4. Churn patterns across contract, internet service and tech support.

SELECT
    c.contract,
    s.internet_service,
    s.tech_support,
    COUNT(*) AS customers,
    ROUND(AVG(c.churn_flag) * 100, 1) AS churn_rate_pct,
    ROUND(
        AVG(c.churn_flag) /
        NULLIF((SELECT AVG(churn_flag) FROM customers), 0),
        2
    ) AS times_overall_churn_rate
FROM customers c
JOIN services s
    ON s.customer_id = c.customer_id
GROUP BY
    c.contract,
    s.internet_service,
    s.tech_support
HAVING COUNT(*) >= 100
ORDER BY churn_rate_pct DESC
LIMIT 8;


-- Q5. Cumulative share of churners by customer tenure.

SELECT
    tenure_months,
    churners,
    cumulative_churners,
    cumulative_pct_of_all_churners
FROM vw_tenure_curve
WHERE tenure_months IN (1, 3, 6, 12, 24, 36, 48, 72)
ORDER BY tenure_months;


-- Q6. Churn rate and average monthly charges by tenure group.

SELECT
    tenure_band,
    COUNT(*) AS customers,
    ROUND(AVG(churn_flag) * 100, 1) AS churn_rate_pct,
    ROUND(AVG(monthly_charges), 2) AS avg_monthly_charges
FROM customers
GROUP BY tenure_band
ORDER BY MIN(tenure_months);


-- Q7. Churn rate across monthly bill quartiles.

WITH quartiled AS (
    SELECT
        customer_id,
        churn_flag,
        monthly_charges,
        NTILE(4) OVER (
            ORDER BY monthly_charges, customer_id
        ) AS bill_quartile
    FROM customers
)
SELECT
    bill_quartile,
    MIN(monthly_charges) AS from_bill,
    MAX(monthly_charges) AS to_bill,
    COUNT(*) AS customers,
    ROUND(AVG(churn_flag) * 100, 1) AS churn_rate_pct
FROM quartiled
GROUP BY bill_quartile
ORDER BY bill_quartile;


-- Q8. Estimated gross profit at risk by risk and value segment.

SELECT
    segment,
    customers,
    avg_predicted_churn,
    actual_churn_rate,
    gross_profit_at_risk_12m,
    ROUND(
        100.0 * gross_profit_at_risk_12m /
        NULLIF(SUM(gross_profit_at_risk_12m) OVER (), 0),
        1
    ) AS pct_of_total_gross_profit_at_risk
FROM vw_risk_value_matrix
ORDER BY gross_profit_at_risk_12m DESC;


-- Q9. Distribution of expected loss across five customer groups.

WITH banded AS (
    SELECT
        customer_id,
        expected_loss_12m,
        NTILE(5) OVER (
            ORDER BY expected_loss_12m DESC, customer_id
        ) AS fifth
    FROM customer_scores
)
SELECT
    fifth AS customer_fifth_1_is_top,
    COUNT(*) AS customers,
    ROUND(SUM(expected_loss_12m), 2) AS expected_loss_12m,
    ROUND(
        100.0 * SUM(expected_loss_12m) /
        NULLIF(SUM(SUM(expected_loss_12m)) OVER (), 0),
        1
    ) AS pct_of_total_expected_loss
FROM banded
GROUP BY fifth
ORDER BY fifth;


-- Q10. Top three profitable retention opportunities within each contract type.

SELECT
    contract,
    rank_in_contract,
    customer_id,
    churn_probability,
    value_12m,
    offer_name,
    net_benefit
FROM (
    SELECT
        contract,
        customer_id,
        churn_probability,
        value_12m,
        offer_name,
        net_benefit,
        ROW_NUMBER() OVER (
            PARTITION BY contract
            ORDER BY net_benefit DESC, customer_id
        ) AS rank_in_contract
    FROM vw_customer_360
    WHERE net_benefit > 0
) ranked_customers
WHERE rank_in_contract <= 3
ORDER BY contract, rank_in_contract;


-- Q11. Estimated return by retention offer.

SELECT
    offer_name,
    primary_driver,
    customers_targeted,
    total_cost,
    expected_gross_profit_saved,
    net_benefit,
    roi_per_dollar
FROM vw_offer_summary
ORDER BY net_benefit DESC;


-- Q12. Retention budget optimizer.

SET @budget = 25000;

SELECT
    @budget AS available_budget,
    COUNT(*) AS customers_targeted,
    ROUND(COALESCE(SUM(offer_cost), 0), 2) AS actual_spend,
    ROUND(
        COALESCE(SUM(expected_gross_profit_saved), 0),
        2
    ) AS expected_gross_profit_saved,
    ROUND(COALESCE(SUM(net_benefit), 0), 2) AS estimated_net_benefit,
    ROUND(
        COALESCE(SUM(net_benefit), 0) /
        NULLIF(SUM(offer_cost), 0),
        2
    ) AS roi_per_dollar,
    ROUND(
        @budget - COALESCE(SUM(offer_cost), 0),
        2
    ) AS remaining_budget
FROM vw_customer_360
WHERE net_benefit > 0
  AND cumulative_offer_cost <= @budget;


-- Q13. Compare estimated outcomes across different budget levels.

SELECT
    b.budget,
    COUNT(c.customer_id) AS customers_targeted,
    ROUND(COALESCE(SUM(c.offer_cost), 0), 2) AS actual_spend,
    ROUND(
        COALESCE(SUM(c.expected_gross_profit_saved), 0),
        2
    ) AS expected_gross_profit_saved,
    ROUND(
        COALESCE(SUM(c.net_benefit), 0),
        2
    ) AS estimated_net_benefit,
    ROUND(
        COALESCE(SUM(c.net_benefit), 0) /
        NULLIF(SUM(c.offer_cost), 0),
        2
    ) AS roi_per_dollar,
    ROUND(
        b.budget - COALESCE(SUM(c.offer_cost), 0),
        2
    ) AS remaining_budget
FROM (
    SELECT 5000 AS budget
    UNION ALL SELECT 10000
    UNION ALL SELECT 25000
    UNION ALL SELECT 50000
    UNION ALL SELECT 75000
) b
LEFT JOIN vw_customer_360 c
    ON c.net_benefit > 0
   AND c.cumulative_offer_cost <= b.budget
GROUP BY b.budget
ORDER BY b.budget;


-- Q14. Compare blanket retention offers with priority-based targeting.

WITH blanket AS (
    SELECT
        COUNT(*) AS customers,
        COALESCE(SUM(o.cost_per_customer), 0) AS spend,
        COALESCE(
            SUM(
                c.churn_probability
                * o.assumed_save_rate
                * c.value_12m
            ),
            0
        ) AS expected_gross_profit_saved
    FROM vw_customer_360 c
    CROSS JOIN (
        SELECT
            cost_per_customer,
            assumed_save_rate
        FROM offers
        WHERE offer_id = 2
    ) o
    WHERE c.risk_tier = 'High'
),
smart AS (
    SELECT
        COUNT(*) AS customers,
        COALESCE(SUM(offer_cost), 0) AS spend,
        COALESCE(SUM(expected_gross_profit_saved), 0)
            AS expected_gross_profit_saved
    FROM vw_customer_360
    WHERE net_benefit > 0
      AND cumulative_offer_cost <= (
          SELECT spend FROM blanket
      )
)
SELECT
    'Same offer to every High-risk customer' AS approach,
    customers,
    ROUND(spend, 2) AS actual_spend,
    ROUND(expected_gross_profit_saved, 2)
        AS expected_gross_profit_saved,
    ROUND(expected_gross_profit_saved - spend, 2)
        AS estimated_net_benefit
FROM blanket

UNION ALL

SELECT
    'Priority-based targeting with matched offers' AS approach,
    customers,
    ROUND(spend, 2) AS actual_spend,
    ROUND(expected_gross_profit_saved, 2)
        AS expected_gross_profit_saved,
    ROUND(expected_gross_profit_saved - spend, 2)
        AS estimated_net_benefit
FROM smart;


-- Q15. Compare predicted and actual churn across risk tiers.

SELECT
    risk_tier,
    COUNT(*) AS customers,
    ROUND(
        AVG(churn_probability) * 100,
        2
    ) AS avg_predicted_churn_pct,
    ROUND(
        AVG(churn_flag) * 100,
        2
    ) AS actual_churn_pct,
    ROUND(
        (AVG(churn_probability) - AVG(churn_flag)) * 100,
        2
    ) AS prediction_gap_percentage_points
FROM vw_customer_360
GROUP BY risk_tier
ORDER BY FIELD(risk_tier, 'High', 'Medium', 'Low');
