
  
    
    

    create  table
      "warehouse"."main"."fct_product_performance_simple__dbt_tmp"
  
    as (
      

WITH product_sales AS (
    SELECT 
        p.product_sk,
        p.product_name,
        p.product_category as category,
        o.order_date,
        
        -- Basic metrics
        COUNT(DISTINCT o.order_sk) as orders_count,
        SUM(oi.item_quantity) as units_sold,
        SUM(oi.item_total_price) as revenue
        
    FROM "warehouse"."main"."stg_products" p
    LEFT JOIN "warehouse"."main"."stg_order_items" oi ON p.product_sk = oi.product_fk
    LEFT JOIN "warehouse"."main"."stg_orders" o ON oi.order_fk = o.order_sk
    WHERE o.order_date IS NOT NULL
    GROUP BY 1, 2, 3, 4
)

SELECT 
    product_sk,
    product_name,
    category,
    
    -- Lifetime metrics
    COUNT(DISTINCT order_date) as active_days,
    SUM(orders_count) as total_orders,
    SUM(units_sold) as total_units_sold,
    ROUND(SUM(revenue), 2) as total_revenue,
    
    -- Dates
    MIN(order_date) as first_sale_date,
    MAX(order_date) as last_sale_date,
    
    -- Metadata
    CURRENT_TIMESTAMP as last_updated

FROM product_sales
GROUP BY 1, 2, 3
ORDER BY total_revenue DESC
    );
  
  