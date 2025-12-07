
    
    

select
    order_sk as unique_field,
    count(*) as n_records

from "warehouse"."main"."stg_orders"
where order_sk is not null
group by order_sk
having count(*) > 1


