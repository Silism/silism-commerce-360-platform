
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select product_price
from "warehouse"."main"."stg_products"
where product_price is null



  
  
      
    ) dbt_internal_test