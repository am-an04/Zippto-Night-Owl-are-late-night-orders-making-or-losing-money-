import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from .build import OUT, ROOT

C = "control"
F = "free_delivery"
G = "experiment_group"


def save(df, name):
    df.to_csv(OUT / (name + ".csv"), index=False)


def queries():
    return [
        s.strip()
        for s in (ROOT / "sql/questions.sql").read_text().split(";")
        if s.strip()
    ]


def economics(db):
    for tag, keys in [
        ("city_band", "city,band"),
        ("store", "city,store_id,band"),
        ("hour", "hr,band"),
        ("trend", "wk,band"),
        ("total", "band"),
        ("arm", "experiment_group,band"),
    ]:
        frame = db.sql(
            f"""select {keys},count(order_id) orders,sum(gmv) gross,sum(refund) refunds,
         sum(discount) discounts,sum(delivery_fee) fees,sum(revenue) rev,sum(rider) riders,
         sum(pack) packaging,sum(allocated) store_cost,sum(variable_cm) before_fixed,
         sum(cm) margin,sum(cm)/nullif(count(order_id),0) cm_each,
         countif(order_id is null) idle from ledger group by all order by {keys}"""
        ).df()
        save(frame, tag)
    save(
        db.sql(
            """select city,count(*) nights,countif(n=0) idle,sum(fixed) cost,
      sum(if(n=0,fixed,0)) idle_cost,avg(n) demand from nights group by city order by city"""
        ).df(),
        "capacity",
    )
    x = (
        pd.read_csv(OUT / "city_band.csv")
        .query("band=='Night'")
        .merge(pd.read_csv(OUT / "capacity.csv"), on="city")
    )
    x["break_even_orders_per_night"] = x.cost / x.nights / (x.before_fixed / x.orders)
    for v in [0.8, 1, 1.2, 1.5]:
        x[f"volume_{v}"] = x.before_fixed * v - x.cost
    x["fixed_less_20pct"] = x.before_fixed - 0.8 * x.cost
    save(x, "sensitivity")


def minimum_detectable_effect(se, power=0.80, alpha=0.05):
    """Approximate two-sided MDE using the observed user-level standard error."""
    if not np.isfinite(se) or se < 0 or not 0.5 < power < 1 or not 0 < alpha < 1:
        raise ValueError("Invalid standard error, power or significance level")
    return se * (stats.norm.ppf(1 - alpha / 2) + stats.norm.ppf(power))


def contrast(users, metric, week=0):
    # Delta method for ratio of totals. Influence values cluster all orders by user.
    estimates = []
    for g in [C, F]:
        h = users[users[G] == g]
        if metric == "AOV":
            est = h.gross.sum() / h.orders.sum()
            influence = (h.gross - est * h.orders) / h.orders.mean()
        else:
            influence = h[metric]
            est = influence.mean()
        estimates.append((est, influence.var() / len(h), len(h)))
    (a, v, n), (b, w, m) = estimates
    delta = b - a
    se = np.sqrt(v + w)
    df = (v + w) ** 2 / (v * v / (n - 1) + w * w / (m - 1))
    width = stats.t.ppf(0.975, df) * se
    return dict(
        week=week,
        metric=metric,
        control=a,
        free=b,
        difference=delta,
        standard_error=se,
        low=delta - width,
        high=delta + width,
        p=2 * stats.t.sf(abs(delta / se), df),
        lift_pct=(
            100 * delta / a
            if a > 0
            and metric not in ("day_change", "day_cm_change", "late_minus_early")
            else np.nan
        ),
    )


def experiment(db):
    u = db.sql("""select customer_id,experiment_group,city from experiment_assignment
          join customers using(customer_id)""").df().set_index("customer_id")
    orders = db.sql(
        "select customer_id,wk,band,gmv,variable_cm,cm,delivery_fee from facts"
    ).df()

    def totals(df):
        return (
            df.groupby("customer_id")
            .agg(
                orders=("gmv", "size"),
                gross=("gmv", "sum"),
                marginal=("variable_cm", "sum"),
                allocated_cm=("cm", "sum"),
                fees=("delivery_fee", "sum"),
            )
            .reindex(u.index, fill_value=0)
        )

    night = orders[orders.band == "Night"]
    pre = totals(orders[orders.wk < 1])
    day = totals(orders[(orders.wk > 0) & (orders.band == "Day")])
    u["baseline"] = pre.orders
    u["baseline_spend"] = pre.gross
    u["day_after"] = day.orders
    u["day_change"] = day.orders - pre.orders
    u["spend_after"] = day.gross
    u["day_cm_change"] = day.marginal - pre.marginal
    results = []
    for wk in range(9):
        a = u.join(totals(night if not wk else night[night.wk == wk]))
        a["conversion"] = a.orders.gt(0).astype(int)
        if not wk:
            full = a.copy()
            a["all_marginal"] = a.marginal + day.marginal
            save(
                a.groupby(G)
                .agg(
                    assigned=("orders", "size"),
                    buyers=("conversion", "sum"),
                    orders=("orders", "sum"),
                    fees=("fees", "sum"),
                )
                .reset_index(),
                "arms",
            )
        metrics = [
            "orders",
            "conversion",
            "AOV",
            "gross",
            "marginal",
            "allocated_cm",
            "fees",
        ]
        if not wk:
            metrics += [
                "baseline",
                "baseline_spend",
                "day_change",
                "day_cm_change",
                "all_marginal",
            ]
        results.extend(contrast(a, k, wk) for k in metrics)
    early = totals(night[night.wk <= 4]).orders
    u["late_minus_early"] = (full.orders - 2 * early) / 4
    results.append(contrast(u, "late_minus_early"))
    r = pd.DataFrame(results)
    effects = r[r.week == 0].copy()
    selected = effects.metric.isin(["orders", "marginal"])
    effects.loc[selected, "mde_80"] = effects.loc[selected, "standard_error"].map(
        minimum_detectable_effect
    )
    save(effects, "effects")
    save(r[r.week > 0], "weekly")
    for name, group in [("cohorts", []), ("cohorts_by_arm", [G])]:
        full["segment"] = np.select(
            [full.orders == 0, full.orders == 1], ["None", "Once"], "Repeat"
        )
        save(
            full.groupby(group + ["segment"])
            .agg(
                users=("orders", "size"),
                before=("baseline", "mean"),
                after=("day_after", "mean"),
                change=("day_change", "mean"),
                spend_before=("baseline_spend", "mean"),
                spend_after=("spend_after", "mean"),
            )
            .reset_index(),
            name,
        )
    ct = pd.crosstab(u.city, u[G])
    ct.to_csv(OUT / "balance.csv")
    save(
        pd.DataFrame(
            [
                dict(
                    srm_p=stats.chisquare(ct.sum()).pvalue,
                    city_p=stats.chi2_contingency(ct).pvalue,
                    wrong_fees=db.sql(
                        "select count(*) from post where band='Night' and delivery_fee<>if(experiment_group='control',25,0)"
                    ).fetchall()[0][0],
                )
            ]
        ),
        "integrity",
    )


def forecast(db):
    daily = db.sql("select dt,sum(n) as y from nights group by dt order by dt").df()
    save(daily, "daily")
    y = daily.y.to_numpy()

    def models(t):
        fit = ExponentialSmoothing(
            t, seasonal_periods=7, seasonal="add", initialization_method="estimated"
        ).fit()
        return {
            "last_week": np.tile(t[-7:], 4),
            "weekday_mean": np.tile(t.reshape(-1, 7).mean(0), 4),
            "seasonal_ETS": np.asarray(fit.forecast(28)),
            "flat": np.repeat(t.mean(), 28),
        }

    scores = []
    for i in [28, 35, 42, 49]:
        for k, v in models(y[:i]).items():
            err = y[i : i + 7] - v[:7]
            scores.append(
                dict(train_days=i, model=k, MAE=np.abs(err).mean(), MSE=(err**2).mean())
            )
    s = pd.DataFrame(scores)
    save(s, "folds")
    val = s.groupby("model").mean().drop(columns="train_days").sort_values("MAE")
    val["RMSE"] = np.sqrt(val.pop("MSE"))
    val.to_csv(OUT / "validation.csv")
    best = val.index[0]
    pred = models(y)[best].reshape(4, 7).sum(1)
    # Reuse complete weeks to preserve within-week correlation.
    weeks = y.reshape(-1, 7).sum(1)
    noise = np.random.default_rng(42).choice(weeks - weeks.mean(), (10000, 4))
    low, high = np.quantile(pred + noise, [0.025, 0.975], axis=0)
    save(
        pd.DataFrame(
            dict(
                start=pd.date_range(
                    daily.dt.max() + pd.Timedelta(days=1), periods=4, freq="7D"
                ),
                model=best,
                demand=pred,
                low=low.clip(0),
                high=high,
            )
        ),
        "forecast",
    )
