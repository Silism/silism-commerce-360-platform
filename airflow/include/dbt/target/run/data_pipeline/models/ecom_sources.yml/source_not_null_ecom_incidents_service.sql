
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select service
from "warehouse"."ecom_warehouse"."incidents"
where service is null



  
  
      
    ) dbt_internal_test