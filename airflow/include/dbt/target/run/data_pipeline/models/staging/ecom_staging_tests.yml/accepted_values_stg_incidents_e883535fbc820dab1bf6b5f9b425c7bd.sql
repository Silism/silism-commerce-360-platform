
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    

with all_values as (

    select
        affected_service as value_field,
        count(*) as n_records

    from "warehouse"."main"."stg_incidents"
    group by affected_service

)

select *
from all_values
where value_field not in (
    'checkout','search','catalog','payment','auth'
)



  
  
      
    ) dbt_internal_test