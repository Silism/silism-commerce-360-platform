
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select start_time
from "warehouse"."ecom_warehouse"."incidents"
where start_time is null



  
  
      
    ) dbt_internal_test