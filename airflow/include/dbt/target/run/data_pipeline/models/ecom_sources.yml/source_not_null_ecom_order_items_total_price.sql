
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select total_price
from "warehouse"."ecom_warehouse"."order_items"
where total_price is null



  
  
      
    ) dbt_internal_test