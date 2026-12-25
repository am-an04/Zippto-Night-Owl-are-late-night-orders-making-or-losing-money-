select count(*) as orders from facts;
select city,sum(net_gmv) as inr from post group by city order by inr desc;
select 100*avg((band='Night')::int) as night_pct from post;
select band,avg(gmv) as aov from post group by band order by band;
select band,100*avg(punctual::int) as on_time_pct from post group by band order by band;
select band,sum(cm)/count(order_id) as cm_each from ledger group by band order by band;
select city,sum(cm)/count(order_id) as cm_each from ledger where band='Night' group by city order by cm_each limit 1;
select 100*avg((n>=2)::int) as repeat_pct from (select customer_id,count(*) n from post where band='Night' group by customer_id);
select band,100*sum(refund)/sum(gmv) as refunded_pct from post group by band order by band;
select n from quality where issue='duplicate_IDs_removed';
select n from quality where issue='UTC';
with per_user as (
 select a.experiment_group,a.customer_id,count(p.order_id) n
 from experiment_assignment a left join post p on a.customer_id=p.customer_id and p.band='Night'
 group by all)
select avg(n) filter(where experiment_group='free_delivery') as free_rate,
 avg(n) filter(where experiment_group='control') as control_rate,
 100*(free_rate/control_rate-1) as lift_pct from per_user;
