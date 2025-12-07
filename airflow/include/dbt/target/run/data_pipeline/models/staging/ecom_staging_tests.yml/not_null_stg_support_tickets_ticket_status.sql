
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select ticket_status
from "warehouse"."main"."stg_support_tickets"
where ticket_status is null



  
  
      
    ) dbt_internal_test