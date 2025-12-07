
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select incident_sk
from "warehouse"."main"."stg_incidents"
where incident_sk is null



  
  
      
    ) dbt_internal_test