
    
    

with all_values as (

    select
        performance_tier as value_field,
        count(*) as n_records

    from "warehouse"."main"."fct_product_performance"
    group by performance_tier

)

select *
from all_values
where value_field not in (
    'Top 10','Top 20%','Top 50%','Bottom 50%'
)


