
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select spend_amount
from "warehouse"."main"."stg_marketing_spend"
where spend_amount is null



  
  
      
    ) dbt_internal_test