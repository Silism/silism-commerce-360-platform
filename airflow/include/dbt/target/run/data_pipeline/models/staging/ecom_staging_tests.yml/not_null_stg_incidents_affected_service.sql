
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select affected_service
from "warehouse"."main"."stg_incidents"
where affected_service is null



  
  
      
    ) dbt_internal_test