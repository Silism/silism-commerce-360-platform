
    
    

with all_values as (

    select
        severity as value_field,
        count(*) as n_records

    from "warehouse"."ecom_warehouse"."incidents"
    group by severity

)

select *
from all_values
where value_field not in (
    'critical','high','medium','low'
)


