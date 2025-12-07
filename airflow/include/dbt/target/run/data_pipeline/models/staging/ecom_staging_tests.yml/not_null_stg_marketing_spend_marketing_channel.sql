
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select marketing_channel
from "warehouse"."main"."stg_marketing_spend"
where marketing_channel is null



  
  
      
    ) dbt_internal_test