
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select incident_id
from "warehouse"."ecom_warehouse"."incidents"
where incident_id is null



  
  
      
    ) dbt_internal_test