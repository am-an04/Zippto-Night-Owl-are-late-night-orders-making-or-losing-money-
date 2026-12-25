"""Independent pandas reference. No dependency on cleaned tables for expected values."""

import zipfile, re, json
import pandas as pd
import numpy as np
from .analysis import queries, OUT, save


def reference(path):
    z = zipfile.ZipFile(path)

    def read(n):
        return pd.read_csv(z.open(n + ".csv"))

    raw = read("orders")
    utc = raw.source_system.eq("legacy_pos")
    dup = len(raw) - raw.order_id.nunique()
    d = raw.drop_duplicates("order_id", keep="last")
    f = d[d.gmv < 0].set_index("order_id").gmv
    x = d[(~d.is_test) & (d.status == "DELIVERED")].copy()
    n = len(x)
    t = pd.to_datetime(x.created_at, format="mixed", utc=True)
    x["time"] = (
        t.dt.tz_convert("Asia/Kolkata")
        .dt.tz_localize(None)
        .where(x.source_system != "app", t.dt.tz_localize(None))
    )
    x = x[x.time >= pd.Timestamp("2026-09-28")].copy()
    stores = read("stores")
    x.city = x.store_id.map(stores.set_index("store_id").city)
    x["back"] = -(x.order_id + "-R").map(f).fillna(0)
    x["net"] = x.gmv - x.back
    c = json.loads(z.read("cost_sheet.json"))
    x["v"] = (
        c["gross_margin_on_goods"] * (x.gmv - x.discount)
        + x.delivery_fee
        - c["packaging_cost_per_order"]
        - x.time.dt.hour.map(
            read("cost_rider_by_hour").set_index("hour").rider_cost_per_order
        )
    )
    fixed = (
        stores[stores.night_enabled].city.value_counts()
        * 56
        * c["night_store_cost_per_store_per_night_inr"]
    )
    day = x[x.time.dt.hour >= 4]
    night = x[x.time.dt.hour < 4]
    city = (night.groupby("city").v.sum() - fixed) / night.city.value_counts()
    counts = night.customer_id.value_counts()
    a = read("experiment_assignment")
    rates = a.customer_id.map(counts).fillna(0).groupby(a.experiment_group).mean()

    def both(fn):
        return [("Day", fn(day)), ("Night", fn(night))]

    return [
        [(n,)],
        list(x.groupby("city").net.sum().sort_values(ascending=False).items()),
        [(100 * len(night) / len(x),)],
        both(lambda s: s.gmv.mean()),
        both(lambda s: 100 * (s.delivered_minutes <= s.promised_minutes).mean()),
        [("Day", day.v.mean()), ("Night", (night.v.sum() - fixed.sum()) / len(night))],
        [(city.idxmin(), city.min())],
        [(100 * (counts > 1).mean(),)],
        both(lambda s: 100 * s.back.sum() / s.gmv.sum()),
        [(dup,)],
        [(utc.sum(),)],
        [
            (
                rates.free_delivery,
                rates.control,
                100 * (rates.free_delivery / rates.control - 1),
            )
        ],
    ]


notes = [
    "All 16 weeks • count unique delivered IDs after exclusions. This is the analysis base.",
    "Post • INR gross less linked refunds by original city. First city leads in net sales.",
    "Post • night / all delivered × 100. Night is a minority of volume.",
    "Post • gross INR / orders. Night baskets are smaller.",
    "Post • % delivered within promise, including ties. Night service meets more promises.",
    "Post • total INR contribution / deliveries. Night loses money after fixed cost.",
    "Post • lowest night INR contribution / order. First target for review.",
    "Post • % night buyers with at least two night orders. Repeat is common among buyers.",
    "Post • refunded INR / gross INR × 100. Night has higher refund intensity.",
    "Raw • excess transaction IDs, all statuses before test exclusion. Exact matches alone undercount.",
    "Raw • Z timestamps including copies. Unconverted times misclassify orders.",
    "Post • night orders / assigned, then % change vs control. More volume does not establish profit.",
]


def check(db, path):
    questions = re.findall(
        r"^\d+\. (.+)",
        zipfile.ZipFile(path).read("questions.md").decode().replace("**", ""),
        re.M,
    )
    expected = reference(path)
    rows = []
    for i, (question, sql, ref, note) in enumerate(
        zip(questions, queries(), expected, notes, strict=True), 1
    ):
        result = db.sql(sql).fetchall()
        for got, want in zip(result, ref, strict=True):
            for v, r in zip(got, want, strict=True):
                if isinstance(r, str):
                    assert r == v
                else:
                    np.testing.assert_allclose(v, r, atol=1e-7, rtol=1e-11)

        def fmt(a):
            if isinstance(a, float):
                return f"{a:,.6f}" if i == 12 else f"{a:,.2f}"
            return str(a)

        answer = " / ".join(" ".join(map(fmt, line)) for line in result)
        if i == 12:
            answer = "Free / control / lift % = " + answer.replace(
                " / lift %", ""
            ).replace(" ", " / ")
        rows.append(
            [i, question, answer, note, sql, "PASS • independent pandas from raw ZIP"]
        )
    df = pd.DataFrame(
        rows, columns=["Q", "question", "answer", "meaning", "sql", "validation"]
    )
    save(df, "answers")
    (OUT / "answers.md").write_text(
        "# Verified answers • Post = 28 Sep to 22 Nov 2026 IST\n\n"
        + "|".join(df.columns)
        + "\n"
        + "|".join(["---"] * 6)
        + "\n"
        + "\n".join("|".join(str(v).replace("\n", " ") for v in row) for row in rows),
        encoding="utf8",
    )
