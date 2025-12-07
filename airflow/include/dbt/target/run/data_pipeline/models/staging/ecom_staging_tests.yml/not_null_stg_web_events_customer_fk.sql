
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select customer_fk
from "warehouse"."main"."stg_web_events"
where customer_fk is null



  
  
      
    ) dbt_internal_test