
    
    

with all_values as (

    select
        incident_status as value_field,
        count(*) as n_records

    from "warehouse"."main"."stg_incidents"
    group by incident_status

)

select *
from all_values
where value_field not in (
    'open','investigating','resolved','closed'
)


