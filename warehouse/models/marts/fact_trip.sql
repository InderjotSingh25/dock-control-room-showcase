{{ config(materialized='view') }}
-- A view, so 92 million rides are not stored twice
select * from {{ ref('stg_trips') }}
