
  
  create view "warehouse"."main"."stg_support_tickets__dbt_tmp" as (
    

with support_tickets_raw as (
    select
        ticket_id,
        customer_id,
        order_id,
        subject,
        description,
        status,
        priority,
        assigned_to,
        created_at,
        resolved_at,
        resolution_time_minutes,
        current_timestamp as _dbt_processed_at
    from "warehouse"."ecom_warehouse"."support_tickets"
)

select
    ticket_id as ticket_sk,
    customer_id as customer_fk,
    order_id as order_fk,
    subject as ticket_subject,
    description as ticket_description,
    status as ticket_status,
    priority as ticket_priority,
    assigned_to,
    created_at as ticket_created_at,
    resolved_at as ticket_resolved_at,
    resolution_time_minutes as ticket_resolution_minutes,
    (resolved_at - created_at) as ticket_duration,
    _dbt_processed_at
from support_tickets_raw
  );
