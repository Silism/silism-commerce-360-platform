
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select channel
from "warehouse"."ecom_warehouse"."marketing_spend"
where channel is null



  
  
      
    ) dbt_internal_test