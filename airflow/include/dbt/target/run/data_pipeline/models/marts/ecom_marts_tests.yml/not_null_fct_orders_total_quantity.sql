
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select total_quantity
from "warehouse"."main"."fct_orders"
where total_quantity is null



  
  
      
    ) dbt_internal_test