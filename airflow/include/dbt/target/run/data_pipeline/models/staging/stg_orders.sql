
  
  create view "warehouse"."main"."stg_orders__dbt_tmp" as (
    

with orders_raw as (
    select
        order_id,
        customer_id,
        order_date,
        total_amount,
        status,
        shipping_address,
        current_timestamp as _dbt_processed_at
    from "warehouse"."ecom_warehouse"."orders"
)

select
    order_id as order_sk,
    customer_id as customer_fk,
    order_date,
    cast(order_date as date) as order_date_key,
    extract(year from order_date) as order_year,
    extract(month from order_date) as order_month,
    extract(quarter from order_date) as order_quarter,
    extract(week from order_date) as order_week,
    total_amount as order_total_amount,
    status as order_status,
    shipping_address,
    _dbt_processed_at
from orders_raw
  );
