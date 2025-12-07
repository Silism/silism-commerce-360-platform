
    
    

with all_values as (

    select
        marketing_channel as value_field,
        count(*) as n_records

    from "warehouse"."main"."stg_marketing_spend"
    group by marketing_channel

)

select *
from all_values
where value_field not in (
    'google_ads','facebook_ads','instagram_ads','email','affiliate','display'
)


