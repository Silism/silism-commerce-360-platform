
    
    

with all_values as (

    select
        currency as value_field,
        count(*) as n_records

    from "warehouse"."ecom_warehouse"."marketing_spend"
    group by currency

)

select *
from all_values
where value_field not in (
    'USD','EUR','GBP'
)


