
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    

with all_values as (

    select
        amount as value_field,
        count(*) as n_records

    from "warehouse"."ecom_warehouse"."marketing_spend"
    group by amount

)

select *
from all_values
where value_field not in (
    '0'
)



  
  
      
    ) dbt_internal_test