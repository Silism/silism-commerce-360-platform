
    
    

select
    ticket_sk as unique_field,
    count(*) as n_records

from "warehouse"."main"."stg_support_tickets"
where ticket_sk is not null
group by ticket_sk
having count(*) > 1


