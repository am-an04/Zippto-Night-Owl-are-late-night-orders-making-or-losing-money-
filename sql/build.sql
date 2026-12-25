create or replace view timed as
select *, placed::date as dt, hour(placed) as hr,
  if(hour(placed)<4,'Night','Day') as band,
  1+floor((placed::date-date '2026-09-28')/7)::int as wk
from delivered;

create or replace table calendar as
select stamp::date dt from generate_series(date '2026-09-28',
 (select max(dt) from timed),interval 1 day) t(stamp);

create or replace table nights as
select store_id,city,dt,fixed,coalesce(n,0) as n
from stores cross join calendar cross join parameters
left join (select store_id,dt,count(*) n from timed where band='Night' group by all)
using(store_id,dt) where night_enabled;

create or replace table facts as
select t.*, experiment_group, gmv-refund as net_gmv,
 delivered_minutes<=promised_minutes as punctual,
 rate*(gmv-discount)+delivery_fee as revenue,
 rider_cost_per_order as rider, pack, revenue-rider-pack as variable_cm,
 case when band='Night' then p.fixed/n else 0 end as allocated,
 variable_cm-allocated as cm
from timed t join experiment_assignment using(customer_id)
join cost_rider_by_hour r on t.hr=r.hour
cross join parameters p left join nights s using(store_id,dt);

create or replace view post as select * from facts where wk>=1;
-- Empty nights have cost but no order, customer, hour or treatment arm.
create or replace view ledger as
select city,store_id,dt,wk,band,hr,experiment_group,order_id,customer_id,gmv,refund,
 net_gmv,discount,delivery_fee,revenue,rider,pack,variable_cm,allocated,cm,punctual from post
union all
select city,store_id,dt,1+floor((dt-date '2026-09-28')/7)::int,'Night',null,null,null,null,
 0,0,0,0,0,0,0,0,0,fixed,-fixed,null from nights where n=0;
