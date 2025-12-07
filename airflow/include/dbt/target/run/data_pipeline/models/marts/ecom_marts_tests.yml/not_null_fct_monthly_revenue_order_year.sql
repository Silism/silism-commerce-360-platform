
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select order_year
from "warehouse"."main"."fct_monthly_revenue"
where order_year is null



  
  
      
    ) dbt_internal_test