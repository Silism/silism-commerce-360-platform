
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select _dbt_processed_at
from "warehouse"."main"."stg_customers"
where _dbt_processed_at is null



  
  
      
    ) dbt_internal_test