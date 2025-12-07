
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    

select
    spend_sk as unique_field,
    count(*) as n_records

from "warehouse"."main"."stg_marketing_spend"
where spend_sk is not null
group by spend_sk
having count(*) > 1



  
  
      
    ) dbt_internal_test