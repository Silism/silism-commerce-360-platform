
    
    

with all_values as (

    select
        service as value_field,
        count(*) as n_records

    from "warehouse"."ecom_warehouse"."incidents"
    group by service

)

select *
from all_values
where value_field not in (
    'checkout','search','catalog','payment','auth'
)


