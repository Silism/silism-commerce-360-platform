
    
    

select
    spend_id as unique_field,
    count(*) as n_records

from "warehouse"."ecom_warehouse"."marketing_spend"
where spend_id is not null
group by spend_id
having count(*) > 1


