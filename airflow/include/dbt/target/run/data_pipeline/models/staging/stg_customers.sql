
  
  create view "warehouse"."main"."stg_customers__dbt_tmp" as (
    

with customers_raw as (
    select
        customer_id,
        first_name,
        last_name,
        email,
        phone,
        address,
        city,
        country,
        registration_date,
        current_timestamp as _dbt_processed_at
    from "warehouse"."ecom_warehouse"."customers"
)

select
    customer_id as customer_sk,
    first_name,
    last_name,
    email,
    phone,
    address,
    city,
    country,
    registration_date,
    _dbt_processed_at
from customers_raw
  );
