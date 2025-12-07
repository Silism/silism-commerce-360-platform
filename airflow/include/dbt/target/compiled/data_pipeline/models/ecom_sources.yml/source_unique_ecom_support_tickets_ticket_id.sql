
    
    

select
    ticket_id as unique_field,
    count(*) as n_records

from "warehouse"."ecom_warehouse"."support_tickets"
where ticket_id is not null
group by ticket_id
having count(*) > 1


