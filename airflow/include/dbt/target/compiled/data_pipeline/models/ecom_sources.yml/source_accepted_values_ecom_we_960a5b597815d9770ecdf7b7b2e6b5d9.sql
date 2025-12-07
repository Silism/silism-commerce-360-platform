
    
    

with all_values as (

    select
        browser as value_field,
        count(*) as n_records

    from "warehouse"."ecom_warehouse"."web_events"
    group by browser

)

select *
from all_values
where value_field not in (
    'chrome','safari','firefox','edge'
)


