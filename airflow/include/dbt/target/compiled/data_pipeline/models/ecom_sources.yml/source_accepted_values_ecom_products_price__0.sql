
    
    

with all_values as (

    select
        price as value_field,
        count(*) as n_records

    from "warehouse"."ecom_warehouse"."products"
    group by price

)

select *
from all_values
where value_field not in (
    '0'
)


