
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    

with all_values as (

    select
        incident_severity as value_field,
        count(*) as n_records

    from "warehouse"."main"."stg_incidents"
    group by incident_severity

)

select *
from all_values
where value_field not in (
    'critical','high','medium','low'
)



  
  
      
    ) dbt_internal_test