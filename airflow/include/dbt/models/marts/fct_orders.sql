{{ config(
    materialized='table',
    tags=['ecom', 'marts', 'fact']
) }}

with orders as (
    select * from {{ ref('stg_orders') }}
),
order_items as (
    select * from {{ ref('stg_order_items') }}
),
payments as (
    select * from {{ ref('stg_payments') }}
),
joined as (
    select
        o.order_sk,
        o.customer_fk,
        o.order_date,
        o.order_date_key,
        o.order_year,
        o.order_month,
        o.order_quarter,
        o.order_week,
        o.order_status,
        o.order_total_amount,
        count(distinct oi.order_item_sk) as total_line_items,
        count(distinct oi.product_fk) as unique_products,
        sum(oi.item_quantity) as total_quantity,
        sum(oi.item_total_price) as calculated_order_total,
        max(p.payment_status) as latest_payment_status,
        sum(case when p.payment_status = 'completed' then p.payment_amount else 0 end) as total_paid_amount
    from orders o
    left join order_items oi on o.order_sk = oi.order_fk
    left join payments p on o.order_sk = p.order_fk
    group by 
        o.order_sk,
        o.customer_fk,
        o.order_date,
        o.order_date_key,
        o.order_year,
        o.order_month,
        o.order_quarter,
        o.order_week,
        o.order_status,
        o.order_total_amount
)

select
    {{ dbt_utils.generate_surrogate_key(['order_sk', 'order_date']) }} as fact_order_key,
    *,
    current_timestamp as _dbt_loaded_at
from joined
