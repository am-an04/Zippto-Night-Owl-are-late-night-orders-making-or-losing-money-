"""Queries are authored here. City, week, hour and band are bound values."""

import duckdb
import pandas as pd
from ..build import DB, OUT
from ..chat import ask


def run(sql, params):
    with duckdb.connect(
        str(DB),
        read_only=True,
        config={"enable_external_access": "false", "threads": "2"},
    ) as db:
        return db.execute(sql, params).df()


def operations(scope):
    filters = []
    params = []
    cities = scope.get("cities", [])
    if cities:
        filters.append("city IN (" + ",".join("?" for _ in cities) + ")")
        params.extend(cities)
    for name, col in [("week", "wk"), ("band", "band"), ("hour", "hr")]:
        if scope.get(name) is not None:
            filters.append(col + " = ?")
            params.append(scope[name])
    where = " WHERE " + " AND ".join(filters) if filters else ""
    # Keep all nonempty deliveries and any unallocated cost rows.
    sql = """WITH selected AS (SELECT * FROM ledger""" + where + """),
    buyers AS (
        SELECT city,band,customer_id,count(order_id) AS purchases
        FROM selected WHERE order_id IS NOT NULL GROUP BY ALL
    ), repeat_rates AS (
        SELECT city,band,100*avg((purchases>=2)::INT) AS repeat_pct FROM buyers GROUP BY ALL
    )
    SELECT city,band,count(order_id) AS orders,sum(gmv) AS gmv_inr,
        sum(net_gmv) AS net_gmv_inr, sum(gmv)/nullif(count(order_id),0) AS aov_inr,
        sum(cm) AS cm_inr, sum(cm)/nullif(count(order_id),0) AS cm_per_order,
        sum(revenue) AS revenue_inr, sum(rider) AS rider_inr, sum(pack) AS packaging_inr,
        sum(allocated) AS store_inr, max(repeat_pct) AS repeat_pct,
        100*avg(punctual::INT) AS on_time_pct,100*sum(refund)/nullif(sum(gmv),0) AS refund_pct
    FROM selected LEFT JOIN repeat_rates USING(city,band)
    GROUP BY city,band ORDER BY cm_per_order"""
    frame = run(sql, params)
    if frame.empty or frame.orders.sum() == 0:
        return dict(
            title="No deliveries in this selection",
            note="Try another hour, week or city.",
            sql=sql,
            params=params,
        )
    pct = scope.get("rider_pct")
    if pct is not None:
        frame["scenario_cm_inr"] = frame.cm_inr + frame.rider_inr * pct / 100
        frame["scenario_cm_per_order"] = frame.scenario_cm_inr / frame.orders.replace(
            0, float("nan")
        )
    detail = ", ".join(cities) or "All cities"
    detail += " · " + (
        f"week {scope['week']}" if scope.get("week") else "all launch weeks"
    )
    if scope.get("hour") is not None:
        detail += f" · {scope['hour']:02d}:00 IST"
    detail += " · " + (scope.get("band") or "day and night")
    note = "Each row covers one city and time band. Contribution includes allocated store costs. Repeat means at least two deliveries within that row."
    if pct is not None:
        note = f"Scenario with rider costs {abs(pct):g}% {'lower' if pct>=0 else 'higher'}. Volume, fees and all other costs stay fixed."
    return dict(title=detail, note=note, frame=frame.round(3), sql=sql, params=params)


def paid():
    sql = """WITH arms AS (
     SELECT count(*)::DOUBLE/nullif(count(*) FILTER (WHERE experiment_group='control'),0) AS scale
     FROM experiment_assignment
    ), totals AS (
      SELECT sum(cm) AS observed_cm, sum(allocated) AS fixed_cost,
       sum(cm+allocated) FILTER (WHERE experiment_group='control') AS control_before_fixed
      FROM ledger WHERE band='Night'
    )
    SELECT observed_cm, fixed_cost, control_before_fixed*scale-fixed_cost AS paid_only_cm,
     paid_only_cm-observed_cm AS estimated_change FROM totals CROSS JOIN arms"""
    return dict(
        title="Paid-only night scenario · all cities, eight weeks (₹)",
        frame=run(sql, []).round(2),
        sql=sql,
        note="Estimate based on paid control users, including nonbuyers. The model scales pre-fixed contribution to all assigned users and subtracts the full store bill once. Actual rollout demand could differ.",
    )


def evidence(plan):
    topic = plan["topic"]
    if topic == "official":
        n, sql, frame, note = ask("Q" + str(plan["number"]))
        question = pd.read_csv(OUT / "answers.csv").question.iloc[n - 1]
        return dict(title=f"Q{n} · {question}", sql=sql, frame=frame, note=note)
    if topic in ("operations", "scenario"):
        return operations(plan["scope"])
    if topic == "paid":
        return paid()
    files = {
        "forecast": (
            "forecast",
            "Four-week night demand",
            "The model repeats a seven-day seasonal pattern without a trend. The range reflects historical variation across just eight weeks.",
        ),
        "experiment": (
            "effects",
            "Fee waiver · free minus control",
            "All assigned users count. The waiver increased night order frequency and reduced contribution before fixed costs. Conversion and AOV intervals include zero. Conversion is a fraction.",
        ),
        "customers": (
            "cohorts",
            "Daytime purchases by night cohort",
            "The groups are self-selected. Repeat night buyers' daytime frequency fell slightly, but these comparisons cannot establish causation.",
        ),
        "policy": (
            "sensitivity",
            "Night economics and the CFO decision",
            "The memo recommends ending the blanket waiver, testing paid service in Bengaluru and Mumbai, and reviewing coverage in Gurugram and Hyderabad. The fee experiment cannot predict closure effects.",
        ),
        "quality": (
            "quality",
            "Data quality audit",
            "Normalize city aliases and UTC times before removing duplicate transaction IDs. Match credits to their original sales using the -R suffix.",
        ),
    }
    if topic in files:
        name, title, note = files[topic]
        df = pd.read_csv(OUT / (name + ".csv"), keep_default_na=False)
        if topic == "policy":
            df = df[
                [
                    "city",
                    "orders",
                    "margin",
                    "cm_each",
                    "demand",
                    "break_even_orders_per_night",
                ]
            ]
        if topic == "experiment":
            df = df[["metric", "control", "free", "difference", "low", "high", "p"]]
        return dict(title=title, note=note, frame=df, source=f"outputs/{name}.csv")
    if topic == "ai":
        return dict(
            title="AI verification",
            note="The first city cleanup missed trailing spaces. Cross-checking store cities caught the discrepancy. The normalized results were checked again against dimension tables.",
            source="docs/verification.md",
        )
    return dict(
        title="Could you narrow the question?",
        note="Try a supported question, a city comparison for weeks 1–8, or a question about the report.",
    )
