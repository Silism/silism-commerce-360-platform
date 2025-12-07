
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    

select
    fact_monthly_revenue_key as unique_field,
    count(*) as n_records

from "warehouse"."main"."fct_monthly_revenue"
where fact_monthly_revenue_key is not null
group by fact_monthly_revenue_key
having count(*) > 1



  
  
      
    ) dbt_internal_test