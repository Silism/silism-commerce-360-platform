
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    

with child as (
    select product_fk as from_field
    from "warehouse"."main"."stg_order_items"
    where product_fk is not null
),

parent as (
    select product_sk as to_field
    from "warehouse"."main"."stg_products"
)

select
    from_field

from child
left join parent
    on child.from_field = parent.to_field

where parent.to_field is null



  
  
      
    ) dbt_internal_test