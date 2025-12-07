
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select item_quantity
from "warehouse"."main"."stg_order_items"
where item_quantity is null



  
  
      
    ) dbt_internal_test