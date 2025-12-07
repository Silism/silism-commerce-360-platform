
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select total_amount
from "warehouse"."ecom_warehouse"."orders"
where total_amount is null



  
  
      
    ) dbt_internal_test