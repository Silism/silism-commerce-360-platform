
    
    

select
    incident_sk as unique_field,
    count(*) as n_records

from "warehouse"."main"."stg_incidents"
where incident_sk is not null
group by incident_sk
having count(*) > 1


