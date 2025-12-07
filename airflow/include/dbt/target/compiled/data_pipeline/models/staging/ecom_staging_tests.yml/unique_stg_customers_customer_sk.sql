
    
    

select
    customer_sk as unique_field,
    count(*) as n_records

from "warehouse"."main"."stg_customers"
where customer_sk is not null
group by customer_sk
having count(*) > 1


