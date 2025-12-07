
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select spend_id
from "warehouse"."ecom_warehouse"."marketing_spend"
where spend_id is null



  
  
      
    ) dbt_internal_test