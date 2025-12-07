{{
    config(
        materialized='table',
        indexes=[
            {'columns': ['customer_sk'], 'unique': True},
            {'columns': ['email']},
            {'columns': ['customer_segment']},
            {'columns': ['registration_date']}
        ]
    )
}}

WITH customer_metrics AS (
    SELECT 
        c.customer_sk,
        COUNT(DISTINCT o.order_sk) as lifetime_orders,
        COALESCE(SUM(oi.item_total_price), 0) as lifetime_revenue,
        MIN(o.order_date) as first_order_date,
        MAX(o.order_date) as last_order_date,
        AVG(oi.item_total_price) as avg_order_value,
        COUNT(DISTINCT DATE_TRUNC('month', o.order_date)) as active_months
    FROM {{ ref('stg_customers') }} c
    LEFT JOIN {{ ref('stg_orders') }} o ON c.customer_sk = o.customer_fk
    LEFT JOIN {{ ref('stg_order_items') }} oi ON o.order_sk = oi.order_fk
    GROUP BY c.customer_sk
),

customer_segments AS (
    SELECT 
        customer_sk,
        lifetime_orders,
        lifetime_revenue,
        first_order_date,
        last_order_date,
        avg_order_value,
        active_months,
        -- RFM Segmentation
        CASE 
            WHEN last_order_date >= CURRENT_DATE - 30 THEN 'Recent'
            WHEN last_order_date >= CURRENT_DATE - 90 THEN 'At Risk'
            WHEN last_order_date >= CURRENT_DATE - 180 THEN 'Dormant'
            ELSE 'Lost'
        END as recency_segment,
        
        CASE 
            WHEN lifetime_orders >= 10 THEN 'High Frequency'
            WHEN lifetime_orders >= 5 THEN 'Medium Frequency'
            WHEN lifetime_orders >= 2 THEN 'Low Frequency'
            ELSE 'One-time'
        END as frequency_segment,
        
        CASE 
            WHEN lifetime_revenue >= 1000 THEN 'High Value'
            WHEN lifetime_revenue >= 500 THEN 'Medium Value'
            WHEN lifetime_revenue >= 100 THEN 'Low Value'
            ELSE 'Minimal Value'
        END as monetary_segment,
        
        -- Customer Lifetime Value (CLV) estimation
        CASE 
            WHEN active_months > 0 THEN 
                (lifetime_revenue / active_months) * 12 * 2  -- Simple CLV: monthly avg * 12 * 2 years
            ELSE lifetime_revenue
        END as estimated_clv,
        
        -- Days since last order
        CASE 
            WHEN last_order_date IS NOT NULL THEN 
                DATE_DIFF('day', last_order_date, CURRENT_DATE)
            ELSE NULL
        END as days_since_last_order
    FROM customer_metrics
)

SELECT 
    c.customer_sk,
    c.first_name || ' ' || c.last_name as customer_name,
    c.email,
    c.phone,
    c.address,
    c.city,
    c.country as nation,
    NULL as region,  -- region column doesn't exist in stg_customers
    c.registration_date,
    
    -- Metrics
    cm.lifetime_orders,
    ROUND(cm.lifetime_revenue, 2) as lifetime_revenue,
    cm.first_order_date,
    cm.last_order_date,
    ROUND(cm.avg_order_value, 2) as avg_order_value,
    cm.active_months,
    
    -- Segmentation
    cs.recency_segment,
    cs.frequency_segment,
    cs.monetary_segment,
    
    -- Combined customer segment
    CASE 
        WHEN cs.recency_segment = 'Recent' AND cs.frequency_segment IN ('High Frequency', 'Medium Frequency') 
             AND cs.monetary_segment IN ('High Value', 'Medium Value') THEN 'Champions'
        WHEN cs.recency_segment = 'Recent' AND cs.monetary_segment IN ('High Value', 'Medium Value') THEN 'Loyal Customers'
        WHEN cs.recency_segment = 'Recent' AND cs.frequency_segment = 'High Frequency' THEN 'Potential Loyalists'
        WHEN cs.recency_segment = 'Recent' THEN 'New Customers'
        WHEN cs.recency_segment = 'At Risk' AND cs.monetary_segment IN ('High Value', 'Medium Value') THEN 'At Risk'
        WHEN cs.recency_segment = 'At Risk' THEN 'Cannot Lose Them'
        WHEN cs.recency_segment = 'Dormant' THEN 'Hibernating'
        ELSE 'Lost'
    END as customer_segment,
    
    ROUND(cs.estimated_clv, 2) as estimated_clv,
    cs.days_since_last_order,
    
    -- Flags
    CASE WHEN cm.lifetime_orders = 1 THEN TRUE ELSE FALSE END as is_one_time_customer,
    CASE WHEN cs.days_since_last_order <= 30 THEN TRUE ELSE FALSE END as is_active_customer,
    CASE WHEN cs.days_since_last_order > 90 THEN TRUE ELSE FALSE END as is_at_risk_customer,
    
    -- Metadata
    CURRENT_TIMESTAMP as last_updated

FROM {{ ref('stg_customers') }} c
LEFT JOIN customer_metrics cm ON c.customer_sk = cm.customer_sk
LEFT JOIN customer_segments cs ON c.customer_sk = cs.customer_sk