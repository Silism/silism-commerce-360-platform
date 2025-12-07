
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select order_total_amount
from "warehouse"."main"."stg_orders"
where order_total_amount is null



  
  
      
    ) dbt_internal_test