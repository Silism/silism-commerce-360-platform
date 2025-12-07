
  
    
    

    create  table
      "warehouse"."main"."fct_monthly_revenue__dbt_tmp"
  
    as (
      

with orders as (
    select * from "warehouse"."main"."stg_orders"
),
payments as (
    select * from "warehouse"."main"."stg_payments"
),
monthly_aggregated as (
    select
        o.customer_fk,
        o.order_year,
        o.order_month,
        count(distinct o.order_sk) as total_orders,
        sum(o.order_total_amount) as total_revenue,
        sum(case when p.payment_status = 'completed' then p.payment_amount else 0 end) as total_paid_amount,
        count(distinct case when o.order_status = 'completed' then o.order_sk end) as completed_orders,
        avg(o.order_total_amount) as avg_order_value
    from orders o
    left join payments p on o.order_sk = p.order_fk
    group by 
        o.customer_fk,
        o.order_year,
        o.order_month
)

select
    md5(cast(coalesce(cast(customer_fk as TEXT), '_dbt_utils_surrogate_key_null_') || '-' || coalesce(cast(order_year as TEXT), '_dbt_utils_surrogate_key_null_') || '-' || coalesce(cast(order_month as TEXT), '_dbt_utils_surrogate_key_null_') as TEXT)) as fact_monthly_revenue_key,
    *,
    current_timestamp as _dbt_loaded_at
from monthly_aggregated
    );
  
  