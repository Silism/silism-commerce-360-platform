
  
  create view "warehouse"."main"."stg_incidents__dbt_tmp" as (
    

with incidents_raw as (
    select
        incident_id,
        title,
        description,
        service,
        severity,
        status,
        start_time,
        end_time,
        resolution_time_minutes,
        impact_description,
        created_at,
        updated_at,
        current_timestamp as _dbt_processed_at
    from "warehouse"."ecom_warehouse"."incidents"
)

select
    incident_id as incident_sk,
    title as incident_title,
    description as incident_description,
    service as affected_service,
    severity as incident_severity,
    status as incident_status,
    start_time as incident_start_time,
    end_time as incident_end_time,
    resolution_time_minutes as incident_resolution_minutes,
    impact_description,
    created_at as incident_created_at,
    updated_at as incident_updated_at,
    (end_time - start_time) as incident_duration,
    _dbt_processed_at
from incidents_raw
  );
