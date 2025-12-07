{{
    config(
        materialized='table',
        indexes=[
            {'columns': ['product_sk']},
            {'columns': ['first_sale_date']}
        ]
    )
}}

WITH product_sales AS (
    SELECT 
        p.product_sk,
        p.product_name,
        p.product_category as category,
        o.order_date,
        
        -- Basic metrics
        COUNT(DISTINCT o.order_sk) as orders_count,
        COUNT(DISTINCT o.customer_fk) as unique_customers,
        SUM(oi.item_quantity) as units_sold,
        SUM(oi.item_total_price) as revenue,
        AVG(oi.item_unit_price) as avg_selling_price
        
    FROM {{ ref('stg_products') }} p
    LEFT JOIN {{ ref('stg_order_items') }} oi ON p.product_sk = oi.product_fk
    LEFT JOIN {{ ref('stg_orders') }} o ON oi.order_fk = o.order_sk
    WHERE o.order_date IS NOT NULL
    GROUP BY 1, 2, 3, 4
),

product_performance AS (
    SELECT 
        product_sk,
        product_name,
        category,
        
        -- Lifetime metrics
        COUNT(DISTINCT order_date) as active_days,
        SUM(orders_count) as total_orders,
        SUM(unique_customers) as total_unique_customers,
        SUM(units_sold) as total_units_sold,
        SUM(revenue) as total_revenue,
        
        -- Average metrics
        AVG(orders_count) as avg_daily_orders,
        AVG(units_sold) as avg_daily_units,
        AVG(revenue) as avg_daily_revenue,
        AVG(avg_selling_price) as avg_price,
        
        -- Recent performance (last 30 days)
        SUM(CASE WHEN order_date >= CURRENT_DATE - 30 THEN revenue ELSE 0 END) as revenue_last_30d,
        SUM(CASE WHEN order_date >= CURRENT_DATE - 30 THEN units_sold ELSE 0 END) as units_last_30d,
        
        -- Dates
        MIN(order_date) as first_sale_date,
        MAX(order_date) as last_sale_date
        
    FROM product_sales
    GROUP BY 1, 2, 3
)

SELECT 
    product_sk,
    product_name,
    category,
    
    -- Core metrics
    active_days,
    total_orders,
    total_unique_customers,
    total_units_sold,
    ROUND(total_revenue, 2) as total_revenue,
    
    -- Averages
    ROUND(avg_daily_orders, 2) as avg_daily_orders,
    ROUND(avg_daily_units, 2) as avg_daily_units,
    ROUND(avg_daily_revenue, 2) as avg_daily_revenue,
    ROUND(avg_price, 2) as avg_price,
    
    -- Recent performance
    ROUND(revenue_last_30d, 2) as revenue_last_30d,
    units_last_30d,
    
    -- Dates
    first_sale_date,
    last_sale_date,
    DATE_DIFF('day', last_sale_date, CURRENT_DATE) as days_since_last_sale,
    
    -- Rankings
    ROW_NUMBER() OVER (ORDER BY total_revenue DESC) as revenue_rank,
    ROW_NUMBER() OVER (ORDER BY total_units_sold DESC) as units_rank,
    
    -- Performance tier
    CASE 
        WHEN ROW_NUMBER() OVER (ORDER BY total_revenue DESC) <= 10 THEN 'Top 10'
        WHEN ROW_NUMBER() OVER (ORDER BY total_revenue DESC) <= 50 THEN 'Top 50'
        ELSE 'Other'
    END as performance_tier,
    
    -- Flags
    CASE WHEN last_sale_date >= CURRENT_DATE - 7 THEN TRUE ELSE FALSE END as sold_last_week,
    CASE WHEN first_sale_date >= CURRENT_DATE - 30 THEN TRUE ELSE FALSE END as is_new_product,
    
    -- Metadata
    CURRENT_TIMESTAMP as last_updated

FROM product_performance
ORDER BY total_revenue DESC