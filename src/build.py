"""Ingest only the competition archive. Keep private transaction data under data/."""

import io, json, hashlib, zipfile
from pathlib import Path
import pandas as pd
import duckdb

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
DATA = ROOT / "data"
DB = DATA / "owl.duckdb"
ZIP = "1797833337810-zippto_night_owl_v1.1.zip"
SHA = "51695f151f550dbf3268389acac242c2fae7973002977125c353b34df342946e"
START = pd.Timestamp("2026-09-28")


def local_time(d):
    utc = d.created_at.str.endswith("Z")
    assert (utc == d.source_system.eq("legacy_pos")).all()
    assert set(d.source_system) <= {"legacy_pos", "app"}
    return pd.to_datetime(
        d.created_at.str.rstrip("Z"), format="mixed"
    ) + pd.to_timedelta(utc * 330, unit="m")


def validate_assignment(a, c):
    assert a.customer_id.is_unique and set(a.customer_id) == set(c.customer_id)
    assert a.assigned_at.eq("2026-09-28").all()
    assert set(a.experiment_group) == {"free_delivery", "control"}


def build(path):
    DATA.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    assert (
        hashlib.sha256(Path(path).read_bytes()).hexdigest() == SHA
    ), "Expected original v1.1 ZIP"
    z = zipfile.ZipFile(path)
    cost = json.loads(z.read("cost_sheet.json"))
    # Never expose a partially rebuilt database to the dashboard.
    staging = DATA / "building.duckdb"
    staging.unlink(missing_ok=True)
    db = duckdb.connect(str(staging))
    db.execute("set threads=2")
    profiles = []
    tables = {}

    def put(name, frame):
        db.execute(f"create or replace table {name} as select * from frame")

    for file in z.namelist():
        if not file.endswith(".csv"):
            continue
        name = file[:-4]
        df = pd.read_csv(z.open(file))
        for k, v in df.items():
            n = v.nunique()
            profiles.append(
                [
                    name,
                    len(v),
                    k,
                    str(v.dtype),
                    n,
                    v.isna().sum(),
                    str(v.min()) if v.dtype != "object" or "date" in k else "",
                    str(v.max()) if v.dtype != "object" or "date" in k else "",
                    ", ".join(map(str, v.dropna().unique())) if n <= 30 else "",
                ]
            )
        if name != "orders":
            assert df.iloc[:, 0].is_unique and not df.isna().any().any()
            put(name, df)
        tables[name] = df
    pd.DataFrame(
        profiles,
        columns="file rows field dtype distinct missing min max values".split(),
    ).to_csv(OUT / "dictionary.csv", index=False)
    validate_assignment(tables["experiment_assignment"], tables["customers"])
    d = tables["orders"]
    assert set(d.status) == {"DELIVERED", "REFUNDED", "CANCELLED"}
    assert not d.drop(columns=["promo_code", "delivered_minutes"]).isna().any().any()
    assert d.delivered_minutes.isna().equals(d.status.ne("DELIVERED"))
    qa = {
        "raw": len(d),
        "raw_IST": d.source_system.eq("app").sum(),
        "UTC": d.created_at.str.endswith("Z").sum(),
        "exact_copies": d.duplicated().sum(),
        "duplicate_IDs_removed": d.order_id.duplicated().sum(),
        "test_raw": d.is_test.sum(),
        "missing_promo": d.promo_code.isna().sum(),
        "missing_duration": d.delivered_minutes.isna().sum(),
        "discount_above_positive_GMV": ((d.gmv > 0) & (d.discount > d.gmv)).sum(),
    }
    d["placed"] = local_time(d)
    canonical = (
        d.city.str.strip()
        .str.lower()
        .replace(
            {
                "blr": "bengaluru",
                "bangalore": "bengaluru",
                "bombay": "mumbai",
                "hyd": "hyderabad",
                "gurgaon": "gurugram",
            }
        )
        .str.title()
    )
    qa["city_changes_raw"] = d.city.ne(canonical).sum()
    pd.crosstab(d.city, canonical).to_csv(OUT / "cities.csv")
    d.city = canonical
    for name, key in [
        ("stores", "store_id"),
        ("customers", "customer_id"),
        ("riders", "rider_id"),
    ]:
        ref = tables[name].set_index(key)
        qa[name + "_missing"] = (~d[key].isin(ref.index)).sum()
        qa[name + "_city_mismatch"] = d.city.ne(d[key].map(ref.city)).sum()
        assert d.loc[~d.is_test, "city"].eq(d.loc[~d.is_test, key].map(ref.city)).all()
    norm = d.drop(columns=["created_at", "source_system"]).drop_duplicates()
    assert norm.order_id.is_unique, "Conflicting duplicate, review before proceeding"
    qa["normalized_conflicts"] = norm.order_id.duplicated().sum()
    qa["after_dedup"] = len(norm)
    qa["tests_removed"] = norm.is_test.sum()
    good = norm[~norm.is_test].copy()
    qa["after_tests"] = len(good)
    qa["cancelled"] = good.status.eq("CANCELLED").sum()
    put("excluded", norm[norm.is_test | norm.status.eq("CANCELLED")])
    f = good[good.status.eq("REFUNDED")].copy()
    f["parent"] = f.order_id.str.replace("-R$", "", regex=True)
    b = good[good.status.eq("DELIVERED")].copy()
    linked = f.merge(
        b,
        left_on="parent",
        right_on="order_id",
        how="left",
        validate="many_to_one",
        suffixes=("_r", ""),
    )
    assert linked.order_id.notna().all() and f.gmv.lt(0).all()
    for k in ["customer_id", "store_id", "rider_id"]:
        assert linked[k].eq(linked[k + "_r"]).all()
    b["refund"] = b.order_id.map(-f.groupby("parent").gmv.sum()).fillna(0)
    assert b.refund.le(b.gmv).all() and b.gmv.gt(0).all()
    assert b.discount.between(0, b.gmv).all() and b.delivery_fee.ge(0).all()
    assert b.delivered_minutes.gt(0).all() and b.promised_minutes.gt(0).all()
    assert b.placed.ge(
        pd.to_datetime(
            b.customer_id.map(tables["customers"].set_index("customer_id").signup_date)
        )
    ).all()
    qa["live_invalid_discounts"] = (b.discount > b.gmv).sum()
    qa["unmatched_refunds"] = linked.order_id.isna().sum()
    qa["over_refunded"] = (b.refund > b.gmv).sum()
    qa["invalid_delivery_minutes"] = (b.delivered_minutes <= 0).sum()
    qa.update(
        refunds=len(f),
        delivered=len(b),
        refunds_after_window=f.placed.ge(
            b.placed.max().normalize() + pd.Timedelta(days=1)
        ).sum(),
    )
    assert len(b) + len(f) + qa["cancelled"] == len(good)
    del d, norm, good, tables, df
    put("refunds", f)
    put("delivered", b)
    put("quality", pd.DataFrame(qa.items(), columns=["issue", "n"]))
    db.table("quality").df().to_csv(OUT / "quality.csv", index=False)
    put(
        "parameters",
        pd.DataFrame(
            [
                dict(
                    rate=cost["gross_margin_on_goods"],
                    pack=cost["packaging_cost_per_order"],
                    fixed=cost["night_store_cost_per_store_per_night_inr"],
                )
            ]
        ),
    )
    db.execute((ROOT / "sql/build.sql").read_text())
    assert db.execute(
        "select count(*), count(distinct order_id) from facts"
    ).fetchone() == (len(b), len(b))
    assert (
        db.execute(
            "select count(*) from facts where band='Night' and (wk<1 or allocated=0)"
        ).fetchone()[0]
        == 0
    )
    db.close()
    staging.replace(DB)
