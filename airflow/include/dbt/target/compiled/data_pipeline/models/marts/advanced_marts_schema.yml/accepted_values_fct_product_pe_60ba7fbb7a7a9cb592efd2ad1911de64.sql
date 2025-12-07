
    
    

with all_values as (

    select
        lifecycle_stage as value_field,
        count(*) as n_records

    from "warehouse"."main"."fct_product_performance"
    group by lifecycle_stage

)

select *
from all_values
where value_field not in (
    'New Product','Growing','Stable','Declining'
)


