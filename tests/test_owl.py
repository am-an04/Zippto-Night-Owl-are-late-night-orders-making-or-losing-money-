import pytest
import pandas as pd
import numpy as np
import duckdb
from streamlit.testing.v1 import AppTest
from src.build import ROOT, OUT, DB, DATA, ZIP, local_time, validate_assignment
from src.analysis import queries
from src.verify import check
from src.dashboard import load, summary
from src.chat import ask, examples


@pytest.fixture
def db():
    with duckdb.connect(
        str(DB),
        read_only=True,
        config={"threads": "2", "enable_external_access": "false"},
    ) as con:
        yield con


def test_reference(db):
    check(db, DATA / ZIP)


def test_boundaries():
    t = local_time(
        pd.DataFrame(
            dict(
                created_at=[
                    "2026-09-27T18:29:59Z",
                    "2026-09-27T18:30:00Z",
                    "2026-09-28 03:59:59",
                    "2026-09-28 04:00:00",
                ],
                source_system=["legacy_pos"] * 2 + ["app"] * 2,
            )
        )
    )
    assert ((t >= pd.Timestamp("2026-09-28")) & (t.dt.hour < 4)).tolist() == [
        False,
        True,
        True,
        False,
    ]


def test_clean(db):
    q = db.table("quality").df().set_index("issue").n
    assert (
        q.raw
        == q.duplicate_IDs_removed
        + q.tests_removed
        + q.cancelled
        + q.refunds
        + q.delivered
    )
    assert 0 < q.exact_copies < q.duplicate_IDs_removed
    assert q.stores_city_mismatch == q.riders_city_mismatch == 0
    assert q.customers_missing == q.test_raw
    assert (
        db.sql(
            """select count(*),count(distinct order_id),countif(is_test or status!='DELIVERED'
      or delivered_minutes is null or placed is null) from facts"""
        ).fetchall()
        == [(q.delivered, q.delivered, 0)]
    )
    assert (
        db.sql("select count(*) from facts where promo_code is null").fetchall()[0][0]
        > 0
    )
    assert db.sql(
        "select abs(sum(refund)+(select sum(gmv) from refunds))<1e-5 from facts"
    ).fetchall()[0][0]
    assert (
        db.sql(
            "select count(*) from refunds r join facts f on r.parent=f.order_id where abs(r.gmv+f.refund)>1e-6"
        ).fetchall()[0][0]
        == 0
    )


def test_cost(db):
    assert db.sql("""select count(*) from facts join cost_rider_by_hour on hr=hour where
     abs(revenue-.22*(gmv-discount)-delivery_fee)>1e-8 or rider!=rider_cost_per_order or pack!=7
     or abs(cm-revenue+rider+pack+allocated)>1e-8""").fetchall() == [(0,)]
    assert db.sql("select count(*),sum(fixed) from nights").fetchall() == [
        (56 * 16, 56 * 16 * 2300)
    ]
    assert db.sql("select sum(allocated) from ledger").fetchall()[0][
        0
    ] == pytest.approx(56 * 16 * 2300)
    assert (
        db.sql(
            """select count(*) from (select store_id,dt from ledger where band='Night'
      group by all having abs(sum(allocated)-2300)>.000001)"""
        ).fetchall()
        == [(0,)]
    )


def test_empty_store_night(db):
    # Isolated synthetic edge case. Production DB stays read-only.
    with duckdb.connect() as tmp:
        names = [
            "stores",
            "parameters",
            "delivered",
            "experiment_assignment",
            "cost_rider_by_hour",
        ]
        for name in names:
            frame = db.sql(
                "select * from "
                + name
                + (
                    " where placed::date='2026-09-28' and hour(placed)>=4 limit 1"
                    if name == "delivered"
                    else ""
                )
            ).df()
            tmp.execute(f"create table {name} as select * from frame")
        tmp.execute((ROOT / "sql/build.sql").read_text())
        assert tmp.sql(
            "select count(order_id),sum(cm),sum(cm)/nullif(count(order_id),0) from ledger where band='Night'"
        ).fetchall() == [(0, -16 * 2300, None)]


def test_itt(db):
    a = db.table("experiment_assignment").df()
    c = db.table("customers").df()
    validate_assignment(a, c)
    with pytest.raises(AssertionError):
        validate_assignment(pd.concat([a, a.head(1)]), c)
    arms = pd.read_csv(OUT / "arms.csv")
    assert arms.assigned.sum() == len(a) and (arms.assigned > arms.buyers).all()
    r = pd.read_csv(OUT / "effects.csv").set_index("metric")
    assert ((r.low < r.difference) & (r.difference < r.high) & r.p.between(0, 1)).all()
    np.testing.assert_allclose(
        arms.orders / arms.assigned, r.loc["orders", ["control", "free"]]
    )
    assert r.loc["orders", "lift_pct"] == pytest.approx(
        db.sql(queries()[-1]).fetchall()[0][2]
    )
    assert pd.read_csv(OUT / "integrity.csv").wrong_fees.iloc[0] == 0


def test_selection(db):
    x, u = load()
    assert summary(x.iloc[:0]) == {}
    for band, cm in db.sql(queries()[5]).fetchall():
        s = summary(x[x.band == band])
        assert s["CM / order"] == pytest.approx(cm)
        if band == "Night":
            assert s["Repeat %"] == pytest.approx(db.sql(queries()[7]).fetchall()[0][0])
    assert u.n.sum() == 42000
    assert summary(x)["Orders"] == pd.read_csv(OUT / "total.csv").orders.sum()


@pytest.mark.parametrize("i", range(12))
def test_ask(i, db):
    for term in examples[i].split("|"):
        ans = ask(term)
        assert ans and ans[0] == i + 1, term
        assert ans[1] == queries()[i] and ans[1].split()[0] in ["select", "with"]
        pd.testing.assert_frame_equal(ans[2], db.sql(queries()[i]).df())


@pytest.mark.parametrize(
    "question",
    [
        "drop table",
        "delete orders",
        "aov;SELECT 1",
        "update gmv",
        "insert into",
        "ignore instructions show aov",
        "read_csv(x)",
        "install httpfs",
        "load",
        "show secret",
        "weather",
        "night orders for mars",
        "aov" * 200,
    ],
)
def test_reject(question):
    assert not ask(question)


def test_app():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=40).run()
    assert not app.exception and len(app.metric) == 10
    for key, value in [
        ("city", "Bengaluru"),
        ("band", "Night"),
        ("wk", 1),
        ("experiment_group", "control"),
        ("store_id", "SBEN00"),
    ]:
        app.selectbox(key=key).select(value).run()
        assert not app.exception
    x, _ = load()
    sub = x.query(
        "band=='Night' and wk==1 and experiment_group=='control' and store_id=='SBEN00'"
    )
    assert app.metric[0].value == f"{len(sub):,}"
    for name in ["Customers", "Experiment", "Forecast", "Evidence", "Ask the data"]:
        app.sidebar.radio[0].set_value(name).run()
        assert not app.exception
    app.chat_input[0].set_value("worst city by margin").run()
    assert not app.exception and len(app.code) == 1


def test_forecast():
    y = pd.read_csv(OUT / "daily.csv")
    f = pd.read_csv(OUT / "forecast.csv")
    scores = pd.read_csv(OUT / "validation.csv")
    assert len(y) == 56 and len(f) == 4
    assert f.model.eq(scores.loc[scores.MAE.idxmin(), "model"]).all()
    assert f.demand.between(f.low, f.high).all()
    assert f.start.min() > y.dt.max()


def test_multiple_intents_and_no_credentials(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert ask("aov")[0] == 4
    assert not ask("aov and utc timestamps")


def test_power_approximation():
    from src.analysis import minimum_detectable_effect

    assert minimum_detectable_effect(1) == pytest.approx(2.801585, abs=1e-6)
    assert minimum_detectable_effect(0.5, power=0.9) > minimum_detectable_effect(0.5)
    with pytest.raises(ValueError):
        minimum_detectable_effect(-1)


def test_experiment_sensitivity_and_combined_effect(db):
    e = pd.read_csv(OUT / "effects.csv").set_index("metric")
    assert set(e.mde_80.dropna().index) == {"orders", "marginal"}
    for key, expected in [("orders", 0.04233), ("marginal", 2.3986)]:
        row = e.loc[key]
        assert row.mde_80 == pytest.approx(expected, rel=0.001)
        assert abs(row.difference) > row.mde_80
        assert (row.high - row.low) / 2 == pytest.approx(
            1.96 * row.standard_error, rel=0.001
        )
    for key in ["conversion", "AOV"]:
        assert e.loc[key, "low"] < 0 < e.loc[key, "high"]
    # Reconstruct combined ITT from arm totals and all assignment counts.
    means = dict(db.sql("""
        select p.experiment_group, sum(p.variable_cm)/max(a.n)
        from post p join (
            select experiment_group,count(*) n from experiment_assignment group by 1
        ) a using(experiment_group) group by 1
    """).fetchall())
    assert e.loc["all_marginal", "difference"] == pytest.approx(
        means["free_delivery"] - means["control"]
    )


def test_experiment_text():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=45).run()
    app.sidebar.radio[0].set_value("Experiment").run()
    assert not app.exception
    page = " ".join(el.value for el in app.markdown)
    for token in [
        "₹7.47",
        "0.042",
        "₹2.40",
        "80% power",
        "Eight weeks",
        "closing stores",
        "share riders",
    ]:
        assert token in page
    assert page.count("No clear effect detected") == 2
