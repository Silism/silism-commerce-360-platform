
    
    

with child as (
    select n_regionkey as from_field
    from "snowflake_sample_data"."tpch_sf1"."nation"
    where n_regionkey is not null
),

parent as (
    select r_regionkey as to_field
    from "snowflake_sample_data"."tpch_sf1"."region"
)

select
    from_field

from child
left join parent
    on child.from_field = parent.to_field

where parent.to_field is null


