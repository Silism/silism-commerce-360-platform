
    
    

select
    email as unique_field,
    count(*) as n_records

from "warehouse"."ecom_warehouse"."customers"
where email is not null
group by email
having count(*) > 1


