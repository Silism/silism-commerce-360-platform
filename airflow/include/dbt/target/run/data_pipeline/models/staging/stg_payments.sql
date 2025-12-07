
  
  create view "warehouse"."main"."stg_payments__dbt_tmp" as (
    

with payments_raw as (
    select
        payment_id,
        order_id,
        amount,
        payment_method,
        status,
        transaction_id,
        created_at,
        updated_at,
        current_timestamp as _dbt_processed_at
    from "warehouse"."ecom_warehouse"."payments"
)

select
    payment_id as payment_sk,
    order_id as order_fk,
    amount as payment_amount,
    payment_method,
    status as payment_status,
    transaction_id,
    created_at as payment_created_at,
    updated_at as payment_updated_at,
    (updated_at - created_at) as payment_processing_time,
    _dbt_processed_at
from payments_raw
  );
