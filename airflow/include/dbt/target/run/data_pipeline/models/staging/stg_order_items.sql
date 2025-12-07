
  
  create view "warehouse"."main"."stg_order_items__dbt_tmp" as (
    

with order_items_raw as (
    select
        order_item_id,
        order_id,
        product_id,
        quantity,
        unit_price,
        total_price,
        current_timestamp as _dbt_processed_at
    from "warehouse"."ecom_warehouse"."order_items"
)

select
    order_item_id as order_item_sk,
    order_id as order_fk,
    product_id as product_fk,
    quantity as item_quantity,
    unit_price as item_unit_price,
    total_price as item_total_price,
    (total_price / nullif(unit_price, 0)) as calculated_quantity,  -- validation field
    _dbt_processed_at
from order_items_raw
  );
