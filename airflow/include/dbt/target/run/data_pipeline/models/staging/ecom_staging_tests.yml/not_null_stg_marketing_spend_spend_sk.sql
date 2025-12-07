
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select spend_sk
from "warehouse"."main"."stg_marketing_spend"
where spend_sk is null



  
  
      
    ) dbt_internal_test