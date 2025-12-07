
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select description
from "warehouse"."ecom_warehouse"."support_tickets"
where description is null



  
  
      
    ) dbt_internal_test