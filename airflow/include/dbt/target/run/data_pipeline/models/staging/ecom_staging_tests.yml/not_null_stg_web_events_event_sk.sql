
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select event_sk
from "warehouse"."main"."stg_web_events"
where event_sk is null



  
  
      
    ) dbt_internal_test