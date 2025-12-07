
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select total_line_items
from "warehouse"."main"."fct_orders"
where total_line_items is null



  
  
      
    ) dbt_internal_test