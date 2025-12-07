
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select spend_date
from "warehouse"."ecom_warehouse"."marketing_spend"
where spend_date is null



  
  
      
    ) dbt_internal_test