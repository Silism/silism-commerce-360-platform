
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    

with all_values as (

    select
        subject as value_field,
        count(*) as n_records

    from "warehouse"."ecom_warehouse"."support_tickets"
    group by subject

)

select *
from all_values
where value_field not in (
    'Order not received','Defective product','Wrong item shipped','Billing issue','Return request','Refund status','Product question'
)



  
  
      
    ) dbt_internal_test