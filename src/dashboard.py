from .build import DB, DATA, ZIP, build
import duckdb
import pandas as pd


def load():
    if not DB.exists():
        DATA.mkdir(exist_ok=True)
        if not (DATA / ZIP).exists():
            from urllib.request import urlopen

            with urlopen(
                "https://d2ufls9ug2ki79.cloudfront.net/uploaded/" + ZIP, timeout=45
            ) as r:
                (DATA / ZIP).write_bytes(r.read(12000000))
        build(DATA / ZIP)
    with duckdb.connect(
        str(DB),
        read_only=True,
        config={"enable_external_access": "false", "threads": "2"},
    ) as db:
        ledger = db.sql(
            """select city,store_id,wk,band,experiment_group,hr,
         dense_rank() over(order by customer_id) as buyer, order_id is not null as sale,
         gmv,net_gmv,refund,cm,revenue,rider,pack,allocated,punctual from ledger"""
        ).df()
        people = db.sql(
            "select city,experiment_group,count(*) n from customers join experiment_assignment using(customer_id) group by all"
        ).df()
    return ledger, people


def summary(x):
    orders = x[x.sale]
    n = len(orders)
    if not n:
        return {}
    return {
        "Orders": n,
        "GMV": x.gmv.sum(),
        "Net GMV": x.net_gmv.sum(),
        "AOV": x.gmv.sum() / n,
        "CM / order": x.cm.sum() / n,
        "Repeat %": 100 * orders.buyer.value_counts().ge(2).mean(),
        "On time %": 100 * orders.punctual.mean(),
        "Refund %": 100 * x.refund.sum() / x.gmv.sum(),
        "Night share %": 100 * orders.band.eq("Night").mean(),
        "Total CM": x.cm.sum(),
    }
