{{
    config(
        materialized='table',
        indexes=[
            {'columns': ['cohort_month']},
            {'columns': ['period_number']},
            {'columns': ['cohort_type']}
        ]
    )
}}

WITH customer_cohorts AS (
    SELECT 
        customer_sk,
        DATE_TRUNC('month', first_order_date) as cohort_month,
        first_order_date,
        last_order_date,
        lifetime_revenue,
        lifetime_orders
    FROM {{ ref('dim_customers') }}
    WHERE first_order_date IS NOT NULL
),

order_periods AS (
    SELECT 
        o.customer_fk,
        DATE_TRUNC('month', o.order_date) as order_month,
        SUM(oi.item_total_price) as monthly_revenue,
        COUNT(DISTINCT o.order_sk) as monthly_orders
    FROM {{ ref('stg_orders') }} o
    LEFT JOIN {{ ref('stg_order_items') }} oi ON o.order_sk = oi.order_fk
    GROUP BY 1, 2
),

cohort_data AS (
    SELECT 
        cc.cohort_month,
        op.order_month,
        op.customer_fk,
        
        -- Calculate period number (0 = acquisition month, 1 = month 1, etc.)
        DATE_DIFF('month', cc.cohort_month, op.order_month) as period_number,
        
        op.monthly_revenue,
        op.monthly_orders,
        
        -- Customer metrics
        cc.lifetime_revenue,
        cc.lifetime_orders
        
    FROM customer_cohorts cc
    LEFT JOIN order_periods op ON cc.customer_sk = op.customer_fk
    WHERE op.order_month >= cc.cohort_month  -- Only include periods after acquisition
),

cohort_size_calc AS (
    SELECT 
        cohort_month,
        COUNT(DISTINCT customer_fk) as cohort_size
    FROM cohort_data
    WHERE period_number = 0
    GROUP BY cohort_month
),

cohort_metrics AS (
    SELECT 
        cd.cohort_month,
        cd.period_number,
        
        -- Cohort size and retention
        COUNT(DISTINCT cd.customer_fk) as customers_in_period,
        cs.cohort_size,
        
        -- Revenue metrics
        SUM(cd.monthly_revenue) as total_revenue,
        AVG(cd.monthly_revenue) as avg_revenue_per_customer,
        SUM(cd.monthly_orders) as total_orders,
        AVG(cd.monthly_orders) as avg_orders_per_customer
        
    FROM cohort_data cd
    LEFT JOIN cohort_size_calc cs ON cd.cohort_month = cs.cohort_month
    WHERE cd.monthly_revenue IS NOT NULL
    GROUP BY cd.cohort_month, cd.period_number, cs.cohort_size
),

retention_rates AS (
    SELECT 
        cohort_month,
        period_number,
        customers_in_period,
        cohort_size,
        total_revenue,
        avg_revenue_per_customer,
        total_orders,
        avg_orders_per_customer,
        
        -- Retention rate calculation
        ROUND(
            (customers_in_period::FLOAT / NULLIF(cohort_size, 0)) * 100, 2
        ) as retention_rate,
        
        -- Revenue retention rate
        ROUND(
            (total_revenue / NULLIF(
                FIRST_VALUE(total_revenue) OVER (
                    PARTITION BY cohort_month 
                    ORDER BY period_number 
                    ROWS UNBOUNDED PRECEDING
                ), 0
            )) * 100, 2
        ) as revenue_retention_rate
        
    FROM cohort_metrics
)

-- Final cohort analysis with multiple cohort types
SELECT 
    cohort_month,
    period_number,
    'monthly' as cohort_type,
    
    -- Basic metrics
    cohort_size,
    customers_in_period,
    retention_rate,
    
    -- Revenue metrics
    ROUND(total_revenue, 2) as total_revenue,
    ROUND(avg_revenue_per_customer, 2) as avg_revenue_per_customer,
    revenue_retention_rate,
    
    -- Order metrics
    total_orders,
    ROUND(avg_orders_per_customer, 2) as avg_orders_per_customer,
    
    -- LTV calculations
    CASE 
        WHEN period_number >= 12 THEN
            ROUND(avg_revenue_per_customer * 12, 2)  -- Annualized LTV
        ELSE NULL
    END as estimated_annual_ltv,
    
    -- Cohort health indicators
    CASE 
        WHEN retention_rate >= 20 AND period_number >= 6 THEN 'Healthy'
        WHEN retention_rate >= 10 AND period_number >= 6 THEN 'Average'
        WHEN retention_rate < 10 AND period_number >= 6 THEN 'Poor'
        ELSE 'Too Early'
    END as cohort_health,
    
    -- Period labels for better readability
    CASE 
        WHEN period_number = 0 THEN 'Acquisition Month'
        WHEN period_number = 1 THEN 'Month 1'
        WHEN period_number <= 12 THEN 'Month ' || period_number
        ELSE 'Month ' || period_number || ' (Year ' || (period_number / 12 + 1) || ')'
    END as period_label,
    
    -- Cohort maturity
    CASE 
        WHEN cohort_month >= CURRENT_DATE - 90 THEN 'New Cohort'
        WHEN cohort_month >= CURRENT_DATE - 365 THEN 'Maturing Cohort'
        ELSE 'Mature Cohort'
    END as cohort_maturity,
    
    -- Metadata
    CURRENT_TIMESTAMP as last_updated

FROM retention_rates
WHERE period_number <= 24  -- Limit to 24 months for performance

UNION ALL

-- Quarterly cohorts for longer-term analysis
SELECT 
    DATE_TRUNC('quarter', cohort_month) as cohort_month,
    FLOOR(period_number / 3) as period_number,
    'quarterly' as cohort_type,
    
    -- Aggregated metrics
    SUM(cohort_size) as cohort_size,
    SUM(customers_in_period) as customers_in_period,
    ROUND(AVG(retention_rate), 2) as retention_rate,
    
    -- Revenue metrics
    ROUND(SUM(total_revenue), 2) as total_revenue,
    ROUND(AVG(avg_revenue_per_customer), 2) as avg_revenue_per_customer,
    ROUND(AVG(revenue_retention_rate), 2) as revenue_retention_rate,
    
    -- Order metrics
    SUM(total_orders) as total_orders,
    ROUND(AVG(avg_orders_per_customer), 2) as avg_orders_per_customer,
    
    -- LTV calculations
    CASE 
        WHEN FLOOR(period_number / 3) >= 4 THEN
            ROUND(AVG(avg_revenue_per_customer) * 12, 2)
        ELSE NULL
    END as estimated_annual_ltv,
    
    -- Cohort health indicators
    CASE 
        WHEN AVG(retention_rate) >= 20 AND FLOOR(period_number / 3) >= 2 THEN 'Healthy'
        WHEN AVG(retention_rate) >= 10 AND FLOOR(period_number / 3) >= 2 THEN 'Average'
        WHEN AVG(retention_rate) < 10 AND FLOOR(period_number / 3) >= 2 THEN 'Poor'
        ELSE 'Too Early'
    END as cohort_health,
    
    -- Period labels
    CASE 
        WHEN FLOOR(period_number / 3) = 0 THEN 'Acquisition Quarter'
        ELSE 'Quarter ' || FLOOR(period_number / 3)
    END as period_label,
    
    -- Cohort maturity
    CASE 
        WHEN DATE_TRUNC('quarter', cohort_month) >= DATE_TRUNC('quarter', CURRENT_DATE - 270) THEN 'New Cohort'
        WHEN DATE_TRUNC('quarter', cohort_month) >= DATE_TRUNC('quarter', CURRENT_DATE - 1095) THEN 'Maturing Cohort'
        ELSE 'Mature Cohort'
    END as cohort_maturity,
    
    -- Metadata
    CURRENT_TIMESTAMP as last_updated

FROM retention_rates
WHERE period_number <= 24
GROUP BY 
    DATE_TRUNC('quarter', cohort_month), 
    FLOOR(period_number / 3)

ORDER BY cohort_month, period_number