
    
    

with all_values as (

    select
        affected_service as value_field,
        count(*) as n_records

    from "warehouse"."main"."stg_incidents"
    group by affected_service

)

select *
from all_values
where value_field not in (
    'checkout','search','catalog','payment','auth'
)


