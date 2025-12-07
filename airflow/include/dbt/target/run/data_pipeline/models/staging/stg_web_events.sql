
  
  create view "warehouse"."main"."stg_web_events__dbt_tmp" as (
    

with web_events_raw as (
    select
        event_id,
        session_id,
        customer_id,
        event_type,
        page_url,
        referrer_url,
        device_type,
        browser,
        ip_address,
        event_timestamp,
        properties,
        current_timestamp as _dbt_processed_at
    from "warehouse"."ecom_warehouse"."web_events"
)

select
    event_id as event_sk,
    session_id,
    customer_id as customer_fk,
    event_type,
    page_url,
    referrer_url,
    device_type,
    browser,
    ip_address,
    event_timestamp,
    cast(event_timestamp as date) as event_date_key,
    extract(year from event_timestamp) as event_year,
    extract(month from event_timestamp) as event_month,
    extract(hour from event_timestamp) as event_hour,
    properties,
    _dbt_processed_at
from web_events_raw
  );
