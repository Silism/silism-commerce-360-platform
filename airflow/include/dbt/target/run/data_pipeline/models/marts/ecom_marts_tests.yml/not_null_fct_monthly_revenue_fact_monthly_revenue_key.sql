
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select fact_monthly_revenue_key
from "warehouse"."main"."fct_monthly_revenue"
where fact_monthly_revenue_key is null



  
  
      
    ) dbt_internal_test