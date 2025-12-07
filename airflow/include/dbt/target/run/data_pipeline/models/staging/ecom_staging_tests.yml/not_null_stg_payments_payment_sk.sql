
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select payment_sk
from "warehouse"."main"."stg_payments"
where payment_sk is null



  
  
      
    ) dbt_internal_test