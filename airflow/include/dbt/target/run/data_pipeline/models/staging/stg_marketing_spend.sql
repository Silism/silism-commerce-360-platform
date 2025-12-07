
  
  create view "warehouse"."main"."stg_marketing_spend__dbt_tmp" as (
    

with marketing_spend_raw as (
    select
        spend_id,
        campaign_name,
        channel,
        spend_date,
        amount,
        currency,
        impressions,
        clicks,
        conversions,
        created_at,
        current_timestamp as _dbt_processed_at
    from "warehouse"."ecom_warehouse"."marketing_spend"
)

select
    spend_id as spend_sk,
    campaign_name,
    channel as marketing_channel,
    spend_date,
    extract(year from spend_date) as spend_year,
    extract(month from spend_date) as spend_month,
    amount as spend_amount,
    currency as spend_currency,
    impressions as campaign_impressions,
    clicks as campaign_clicks,
    conversions as campaign_conversions,
    case when clicks > 0 then impressions / nullif(clicks, 0) else null end as ctr,
    case when conversions > 0 then clicks / nullif(conversions, 0) else null end as conversion_rate,
    case when conversions > 0 then amount / nullif(conversions, 0) else null end as cost_per_conversion,
    created_at as spend_recorded_at,
    _dbt_processed_at
from marketing_spend_raw
  );
