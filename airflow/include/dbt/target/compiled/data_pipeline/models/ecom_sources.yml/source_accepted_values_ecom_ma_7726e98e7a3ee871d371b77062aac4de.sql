
    
    

with all_values as (

    select
        channel as value_field,
        count(*) as n_records

    from "warehouse"."ecom_warehouse"."marketing_spend"
    group by channel

)

select *
from all_values
where value_field not in (
    'google_ads','facebook_ads','instagram_ads','email','affiliate','display'
)


