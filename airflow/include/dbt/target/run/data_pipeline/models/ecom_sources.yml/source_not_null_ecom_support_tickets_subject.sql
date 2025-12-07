
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select subject
from "warehouse"."ecom_warehouse"."support_tickets"
where subject is null



  
  
      
    ) dbt_internal_test