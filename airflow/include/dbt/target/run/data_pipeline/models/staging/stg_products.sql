
  
  create view "warehouse"."main"."stg_products__dbt_tmp" as (
    

with products_raw as (
    select
        product_id,
        name,
        category,
        price,
        cost,
        stock_quantity,
        created_at,
        current_timestamp as _dbt_processed_at
    from "warehouse"."ecom_warehouse"."products"
)

select
    product_id as product_sk,
    name as product_name,
    category as product_category,
    price as product_price,
    cost as product_cost,
    (price - cost) as product_margin,
    stock_quantity as current_stock,
    created_at as product_created_at,
    _dbt_processed_at
from products_raw
  );
