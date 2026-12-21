
-- 03_views.sql
-- Reporting views for customer, churn, risk and retention analysis.
-- Run after loading the data into MySQL.

USE churn_retention;


-- 1. Customer-level view with churn scores and retention recommendations.

CREATE OR REPLACE VIEW vw_customer_360 AS
WITH base AS (
    SELECT
        c.customer_id,
        c.gender,
        c.senior_citizen,
        c.partner,
        c.dependents,
        c.tenure_months,
        c.tenure_band,

        CASE c.tenure_band
            WHEN '0-12 mo' THEN 1
            WHEN '13-24 mo' THEN 2
            WHEN '25-48 mo' THEN 3
            ELSE 4
        END AS tenure_band_order,

        c.contract,
        c.paperless_billing,
        c.payment_method,
        c.monthly_charges,
        c.total_charges,
        c.churn_flag,

        CASE c.churn_flag
            WHEN 1 THEN 'Churned'
            ELSE 'Retained'
        END AS churn_status,

        sv.internet_service,
        sv.tech_support,
        sv.online_security,
        sv.num_addon_services,

        sc.churn_probability,
        sc.risk_tier,
        sc.value_12m,
        sc.value_tier,
        sc.segment,
        sc.expected_loss_12m,

        o.offer_id,
        o.offer_name,
        o.driver AS primary_driver,
        o.cost_per_customer AS offer_cost,
        o.assumed_save_rate AS offer_save_rate,

        -- Estimated savings based on the assumed offer save rate.
        ROUND(
            sc.churn_probability
            * o.assumed_save_rate
            * sc.value_12m,
            2
        ) AS expected_gross_profit_saved

    FROM customers c
    JOIN services sv
        ON sv.customer_id = c.customer_id
    JOIN customer_scores sc
        ON sc.customer_id = c.customer_id
    JOIN offers o
        ON o.offer_id = sc.offer_id
),
ranked AS (
    SELECT
        base.*,

        ROUND(
            expected_gross_profit_saved - offer_cost,
            2
        ) AS net_benefit,

        ROW_NUMBER() OVER (
            ORDER BY
                expected_gross_profit_saved - offer_cost DESC,
                customer_id
        ) AS priority_rank

    FROM base
)
SELECT
    ranked.*,

    SUM(offer_cost) OVER (
        ORDER BY priority_rank
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS cumulative_offer_cost

FROM ranked;


-- 2. Churn rate across selected customer dimensions.

CREATE OR REPLACE VIEW vw_segment_summary AS
WITH dims AS (
    SELECT
        'Contract' AS dimension,
        contract AS dimension_value,
        customer_id,
        churn_flag,
        monthly_charges
    FROM customers

    UNION ALL

    SELECT
        'Tenure band',
        tenure_band,
        customer_id,
        churn_flag,
        monthly_charges
    FROM customers

    UNION ALL

    SELECT
        'Payment method',
        payment_method,
        customer_id,
        churn_flag,
        monthly_charges
    FROM customers

    UNION ALL

    SELECT
        'Paperless billing',
        paperless_billing,
        customer_id,
        churn_flag,
        monthly_charges
    FROM customers

    UNION ALL

    SELECT
        'Senior citizen',
        CASE
            WHEN senior_citizen = 1 THEN 'Senior'
            ELSE 'Non-senior'
        END,
        customer_id,
        churn_flag,
        monthly_charges
    FROM customers

    UNION ALL

    SELECT
        'Internet service',
        s.internet_service,
        c.customer_id,
        c.churn_flag,
        c.monthly_charges
    FROM customers c
    JOIN services s
        ON s.customer_id = c.customer_id

    UNION ALL

    SELECT
        'Tech support',
        s.tech_support,
        c.customer_id,
        c.churn_flag,
        c.monthly_charges
    FROM customers c
    JOIN services s
        ON s.customer_id = c.customer_id
)
SELECT
    dimension,
    dimension_value,
    COUNT(*) AS customers,
    SUM(churn_flag) AS churners,

    ROUND(AVG(churn_flag) * 100, 2)
        AS churn_rate_pct,

    ROUND(AVG(monthly_charges), 2)
        AS avg_monthly_charges,

    ROUND(
        AVG(churn_flag) /
        NULLIF((SELECT AVG(churn_flag) FROM customers), 0),
        2
    ) AS churn_lift_vs_overall

FROM dims
GROUP BY
    dimension,
    dimension_value;


-- 3. Churn distribution by customer tenure.

CREATE OR REPLACE VIEW vw_tenure_curve AS
WITH by_month AS (
    SELECT
        tenure_months,
        COUNT(*) AS customers,
        SUM(churn_flag) AS churners
    FROM customers
    GROUP BY tenure_months
)
SELECT
    tenure_months,
    customers,
    churners,

    ROUND(
        100.0 * churners / NULLIF(customers, 0),
        2
    ) AS churn_rate_pct,

    SUM(churners) OVER (
        ORDER BY tenure_months
    ) AS cumulative_churners,

    ROUND(
        100.0 * SUM(churners) OVER (
            ORDER BY tenure_months
        ) /
        NULLIF(SUM(churners) OVER (), 0),
        2
    ) AS cumulative_pct_of_all_churners

FROM by_month;


-- 4. Customer risk and estimated gross profit at risk.

CREATE OR REPLACE VIEW vw_risk_value_matrix AS
SELECT
    sc.segment,
    sc.risk_tier,
    sc.value_tier,

    CASE sc.risk_tier
        WHEN 'High' THEN 1
        WHEN 'Medium' THEN 2
        ELSE 3
    END AS risk_order,

    COUNT(*) AS customers,

    ROUND(AVG(sc.churn_probability), 4)
        AS avg_predicted_churn,

    ROUND(AVG(c.churn_flag), 4)
        AS actual_churn_rate,

    ROUND(SUM(sc.value_12m), 2)
        AS total_value_12m,

    ROUND(SUM(sc.expected_loss_12m), 2)
        AS gross_profit_at_risk_12m

FROM customer_scores sc
JOIN customers c
    ON c.customer_id = sc.customer_id

GROUP BY
    sc.segment,
    sc.risk_tier,
    sc.value_tier;


-- 5. Retention offer performance and estimated return.

CREATE OR REPLACE VIEW vw_offer_summary AS
SELECT
    offer_id,
    offer_name,
    primary_driver,

    COUNT(*) AS customers_targeted,

    ROUND(SUM(offer_cost), 2)
        AS total_cost,

    ROUND(SUM(expected_gross_profit_saved), 2)
        AS expected_gross_profit_saved,

    ROUND(SUM(net_benefit), 2)
        AS net_benefit,

    ROUND(
        SUM(net_benefit) / NULLIF(SUM(offer_cost), 0),
        2
    ) AS roi_per_dollar

FROM vw_customer_360
WHERE net_benefit > 0

GROUP BY
    offer_id,
    offer_name,
    primary_driver;
