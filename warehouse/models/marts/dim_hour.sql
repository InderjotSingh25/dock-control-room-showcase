select h as hour,
       case when h between 6 and 9 then 'Morning peak'
            when h between 10 and 15 then 'Midday'
            when h between 16 and 19 then 'Evening peak'
            else 'Night' end as day_part
from range(24) t(h)
