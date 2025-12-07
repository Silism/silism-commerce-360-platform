
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    

with all_values as (

    select
        priority as value_field,
        count(*) as n_records

    from "warehouse"."ecom_warehouse"."support_tickets"
    group by priority

)

select *
from all_values
where value_field not in (
    'low','medium','high','urgent'
)



  
  
      
    ) dbt_internal_test