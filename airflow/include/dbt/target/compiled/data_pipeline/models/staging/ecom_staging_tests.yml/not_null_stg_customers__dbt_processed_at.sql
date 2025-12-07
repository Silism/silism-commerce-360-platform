
    
    



select _dbt_processed_at
from "warehouse"."main"."stg_customers"
where _dbt_processed_at is null


