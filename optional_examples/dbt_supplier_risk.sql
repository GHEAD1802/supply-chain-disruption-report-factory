-- OPTIONAL / NOT EXECUTED: dbt-style sketch of the gold supplier-risk mart.
{{ config(materialized='table') }}
select
    p.supplier_id,
    count(*) as shipments,
    avg(s.delay_days) as avg_delay_days,
    avg(case when s.delay_days > 3 then 1.0 else 0 end) as late_share
from {{ ref('silver_shipments') }} s
join {{ ref('silver_purchase_orders') }} p on p.po_id = s.po_id
group by p.supplier_id
