
    
    

with all_values as (

    select
        event_type as value_field,
        count(*) as n_records

    from "warehouse"."ecom_warehouse"."web_events"
    group by event_type

)

select *
from all_values
where value_field not in (
    'page_view','add_to_cart','checkout_start','payment_info','purchase'
)


