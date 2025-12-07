
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select fact_order_key
from "warehouse"."main"."fct_orders"
where fact_order_key is null



  
  
      
    ) dbt_internal_test