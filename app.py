"""Zippto Night Owl • presentation layer. Operations dashboard with exploratory scenarios."""

from html import escape
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from src.dashboard import load, summary
from src.build import ROOT, OUT

st.set_page_config(
    page_title="Night Owl | Zippto", layout="wide", initial_sidebar_state="expanded"
)
get_data = st.cache_resource(load)
st.html("""
<style>
:root{--ink:#142f35;--jade:#008274;--paper:#f5f6f7;--muted:#566769;--line:#e2e7e7}
.stApp,[data-testid=stMain], [data-testid=stBottom] {background:var(--paper);color:var(--ink)}
[data-testid=stHeader],[data-testid=stSidebarHeader],[data-testid=stSidebarCollapsedControl],
[data-testid=stSidebarResizeHandle],.stAppDeployButton,[data-testid=stToolbar],footer{display:none!important}
[data-testid=stMainBlockContainer]{padding:99px 3.15vw 52px;max-width:1620px}
[data-testid=stMain]{width:100%!important;margin-left:0!important}
[data-testid=stSidebar] {position:fixed!important;inset:0 0 auto!important;height:76px!important;min-height:0!important;
 width:100%!important;min-width:100%!important;max-width:100%!important;transform:none!important;
 visibility:visible!important;margin:0!important;z-index:991;background:white;border:0;box-shadow:0 1px 4px #162e3505}
[data-testid=stSidebar] > div{width:100%!important;overflow:visible!important;background:white}
[data-testid=stSidebarUserContent]{padding:0!important}
[data-testid=stSidebarContent]{overflow:visible!important;max-height:76px}
.st-key-topnav{height:76px;display:flex!important;flex-flow:row nowrap!important;align-items:center;
 gap:clamp(16px,4vw,72px)!important;padding:0 2vw;background:white;overflow-x:auto;scrollbar-width:thin}
.st-key-topnav > div:first-child{flex:0 0 max-content}
.st-key-topnav > div:last-child{flex:1 0 666px}
.brand{display:flex;align-items:center;gap:11px;white-space:nowrap;font-size:22px;font-weight:750;color:var(--ink)}
.moon{width:36px;height:36px;border-radius:11px;background:var(--jade);position:relative}
.moon:before,.moon:after{content:'';position:absolute;border-radius:50%;width:24px;height:24px;background:white;left:6px;top:6px}
.moon:after{background:var(--jade);left:13px;top:1px;width:22px;height:22px}
.st-key-topnav [role=radiogroup]{display:flex;flex-flow:row nowrap;justify-content:space-between;gap:4px;max-width:1050px}
.st-key-topnav [role=radiogroup] label{padding:10px clamp(8px,1.3vw,22px);margin:0!important;border-radius:10px;white-space:nowrap}
.st-key-topnav [role=radiogroup] label>div:first-child{position:absolute;opacity:0;width:1px}
.st-key-topnav label p{font-size:16px;color:var(--muted);line-height:1.3}
.st-key-topnav label:has(input:checked),.st-key-topnav label:hover{background:#dff4ee}
.st-key-topnav label:has(input:checked) p{color:#007d70;font-weight:700}
.st-key-topnav label:has(input:focus-visible){outline:2px solid var(--jade)}
h1,h2,h3{color:var(--ink)!important;letter-spacing:-.02em!important;padding:0!important}
h1{font-size:clamp(28px,3.1vw,42px)!important;line-height:1.18!important}
h3{font-size:22px!important}
.dates{color:var(--muted);white-space:nowrap;text-align:right;font-size:16px;padding-right:12px}
.stDownloadButton button,.st-key-export button{background:var(--jade);color:white;border:0;border-radius:10px;min-height:44px;font-weight:700}
.stDownloadButton button p{font-weight:650}
.stDownloadButton button:hover{background:#065950;color:white}
[data-baseweb=select]>div{background:white;border:1px solid var(--line);min-height:46px;border-radius:9px}
.st-key-band [data-baseweb=select]>div{border-color:#209b8b;color:var(--jade)}
.st-key-banner{order:-1;background:#0e3e41;color:white;border-radius:16px;padding:22px 2vw;min-height:125px;justify-content:center}
.st-key-banner *{color:white!important}
.story{font-size:clamp(20px,2.1vw,30px);line-height:1.2;font-weight:700;letter-spacing:-.02em}
.detail{font-size:16px;margin-top:8px;color:#ecf8f6}
[data-testid=stMetricLabel] p{color:var(--muted);font-size:15px}
[data-testid=stMetricValue]{font-size:clamp(20px,2.25vw,32px)!important;line-height:1.28;font-weight:700;letter-spacing:-.02em;color:var(--ink)}
.st-key-banner [data-testid=stMetricLabel] p{font-size:16px}
.st-key-maincm [data-testid=stMetricValue]{font-size:clamp(30px,3.4vw,48px)!important}
.st-key-cards [data-testid=stMetric],.st-key-extra [data-testid=stMetric],.st-key-weekly,.st-key-cities,.st-key-analytics{
 background:white;border:1px solid var(--line);border-radius:15px;padding:18px 23px;box-shadow:0 1px 3px #152e3503}
.st-key-cards [data-testid=stMetric],.st-key-extra [data-testid=stMetric]{padding:14px 1.15vw;min-height:101px;justify-content:center}
.st-key-weekly,.st-key-cities{min-height:295px;gap:9px!important}
.cityrow{display:flex;justify-content:space-between;gap:8px;align-items:center;font-size:16px;margin:10px 0 6px}
.track{height:10px;border-radius:12px;background:#dce6e4;overflow:hidden;margin-bottom:13px}
.track:last-child{margin-bottom:0}
.track i{display:block;border-radius:12px;height:100%}
@media(max-width:1000px){
.st-key-cards [data-testid=stHorizontalBlock]{display:grid!important;grid-template-columns:repeat(3,minmax(0,1fr))}
.st-key-cards [data-testid=stColumn]{width:100%!important;min-width:0!important}
.st-key-cards [data-testid=stMetric]{padding:12px}
.st-key-banner [data-testid=stHorizontalBlock]{flex-wrap:wrap}
.dates{font-size:14px}
}
@media(max-width:760px){
.st-key-topnav{padding:0 14px;gap:15px!important}
.st-key-topnav > div:last-child{flex:1 0 620px}
.st-key-cards [data-testid=stHorizontalBlock],.st-key-filters [data-testid=stHorizontalBlock]{display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
.st-key-filters [data-testid=stColumn]{width:100%!important;min-width:0!important}
.st-key-banner{padding:18px}
.st-key-weekly,.st-key-cities,.st-key-analytics{padding:14px}
.dates{text-align:left}
.st-key-cards [data-testid=stMetricLabel] p{font-size:13px}
.cityrow{font-size:14px}
}
.st-key-feature>div:has(>.st-key-banner){order:-1}
.st-key-feature{gap:20px!important}
.st-key-topnav{position:fixed;top:0;left:0;width:100vw!important;height:76px!important;min-height:76px!important;align-items:center!important}
.st-key-topnav [role=radiogroup] label>:nth-child(2):not(:last-child){display:none!important}
.st-key-topnav [role=radiogroup] label{gap:0!important}
.st-key-topnav label p,.st-key-topnav .brand,.story,.detail,.cityrow,.dates,h1,h3,[data-testid=stMetric] p,[data-testid=stMetricValue],.stDownloadButton p,.stSelectbox input{font-family:Arial,sans-serif!important}
.stSelectbox .react-aria-ComboBox>div:has(input){background:white!important;border:1px solid var(--line)!important;min-height:46px!important;border-radius:9px!important;padding-left:8px}
.stSelectbox input{font-size:16px!important;color:var(--ink)!important}
.st-key-band .react-aria-ComboBox>div:has(input),.stSelectbox .react-aria-ComboBox>div:focus-within{border-color:var(--jade)!important}
.st-key-band input{color:var(--jade)!important}
.st-key-cards [data-testid=stMetric],.st-key-extra [data-testid=stMetric]{padding-top:17px}
.st-key-cards [data-testid=stMetricValue]{padding-top:5px}
.st-key-cities .cityrow{margin-top:15px}
.st-key-cities .track{margin-bottom:16px}
@media(min-width:1001px){[data-testid=stMainBlockContainer]>.stVerticalBlock{gap:20px}}
@media(max-width:760px){.st-key-topnav{flex-wrap:wrap!important;gap:0!important;height:96px!important;overflow:hidden;padding:6px 12px}
.st-key-topnav>div:last-child{flex:1 1 100%;overflow-x:auto;min-width:0}
.st-key-topnav [role=radiogroup]{width:max-content}
[data-testid=stMainBlockContainer]{padding-top:113px}}
.st-key-topnav [data-testid=stRadioOption]>div>div:first-child:not([data-testid]){display:none!important}
.st-key-topnav [role=radiogroup]{max-width:935px}
.st-key-cities .track{margin-bottom:14px}
.st-key-banner [data-testid=stMetricLabel] svg{fill:white}
.st-key-cards [data-testid=stMetricValue] {white-space:nowrap}
.st-key-topnav [role=radiogroup] label{cursor:pointer}
@media(max-width:760px){
.st-key-topnav{height:126px!important;padding:4px 10px}
.st-key-topnav [role=radiogroup]{display:grid;grid-template-columns:repeat(3,1fr);width:100%;gap:2px}
.st-key-topnav [role=radiogroup] label{padding:7px 1px;justify-content:center}
.st-key-topnav label p{font-size:13px}
[data-testid=stMainBlockContainer]{padding-top:144px}
.st-key-weekly .scatterlayer .textpoint{display:none}
}
</style>
""")
pages = [
    "Operations",
    "Experiment",
    "Customers",
    "Forecast",
    "Ask the data",
    "Evidence",
]
with st.sidebar.container(key="topnav"):
    st.html('<div class="brand"><span class="moon"></span>Night Owl</div>')
    section = st.radio(
        "Workspace", pages, horizontal=True, label_visibility="collapsed"
    )


def rupees(v, places=2):
    """Indian group separators for rupee amounts."""
    whole, _, fraction = f"{abs(v):.{places}f}".partition(".")
    prefix, tail = whole[:-3], whole[-3:]
    while prefix:
        tail = prefix[-2:] + "," + tail
        prefix = prefix[:-2]
    return ("−" if v < 0 else "") + "₹" + tail + ("." + fraction if fraction else "")


def compact(v):
    if abs(v) >= 1e7:
        return rupees(v / 1e7) + " cr"
    if abs(v) >= 1e5:
        return rupees(v / 1e5) + " lakh"
    return rupees(v)


def economics_frame(x, by):
    d = (
        x.groupby(by, dropna=False)
        .agg(
            orders=("sale", "sum"),
            GMV=("gmv", "sum"),
            revenue=("revenue", "sum"),
            rider=("rider", "sum"),
            packaging=("pack", "sum"),
            fixed=("allocated", "sum"),
            CM=("cm", "sum"),
        )
        .reset_index()
    )
    d["CM per order"] = d.CM / d.orders.replace(0, float("nan"))
    return d


def table(name):
    return pd.read_csv(OUT / (name + ".csv"))


def grid(d, label):
    st.dataframe(d, hide_index=True, width="stretch")
    st.download_button(
        "Download " + label, d.to_csv(index=False), label + ".csv", "text/csv"
    )


def chart(fig):
    fig.update_layout(
        height=335, margin=dict(l=8, r=8, b=8, t=25), colorway=["#007569", "#BE4E2E"]
    )
    st.plotly_chart(fig, width="stretch")


# These are display filters only. The original Day/Night column still drives costs.
HOURS = {
    "All": range(24),
    "Night": range(4),
    "Day": range(4, 24),
    "00:00–01:59": range(2),
    "02:00–03:59": range(2, 4),
    "04:00–09:59": range(4, 10),
    "10:00–13:59": range(10, 14),
    "14:00–17:59": range(14, 18),
    "18:00–21:59": range(18, 22),
    "22:00–23:59": range(22, 24),
    **{f"{h:02d}:00–{h:02d}:59": [h] for h in range(24)},
}
WEEKLY_METRICS = {
    "Orders": "Orders",
    "GMV": "Gross GMV (₹)",
    "AOV": "Average order value (₹)",
    "CM / order": "Contribution per order (₹)",
    "Repeat %": "Repeat rate (%)",
    "On time %": "On-time delivery (%)",
    "Refund %": "Refund rate (%)",
    "Net GMV": "Net GMV (₹)",
    "Total CM": "Total contribution (₹)",
}


def weekly_frame(rows, split=False):
    # Recalculate each ratio from its own weekly population, including distinct buyers.
    groups = ["wk", "band"] if split else "wk"
    values = []
    for keys, block in rows.groupby(groups, sort=True):
        wk, band = keys if split else (keys, "Combined")
        measures = summary(block)
        if not measures:
            measures = {"Orders": 0, "GMV": 0, "Net GMV": 0, "Total CM": block.cm.sum()}
        values.append(
            {
                "Week": int(wk),
                "Band": band,
                **{key: measures.get(key, float("nan")) for key in WEEKLY_METRICS},
            }
        )
    return pd.DataFrame(values)


def trend_chart(frame, metric, split=False):
    label = WEEKLY_METRICS[metric]
    fig = go.Figure()
    for band, part in frame.groupby("Band"):
        color = "#bf542e" if band == "Day" else "#007f73"

        def display(v):
            if pd.isna(v):
                return "Unavailable"
            if metric == "Orders":
                return f"{int(v):,}"
            if "%" in metric:
                return f"{v:.2f}%"
            return rupees(v)

        fig.add_scatter(
            x=part.Week.tolist(),
            y=part[metric].tolist(),
            name=band,
            mode="lines+markers",
            line=dict(color=color, width=3),
            marker_size=9,
            customdata=[display(v) for v in part[metric]],
            hovertemplate="Week %{x} · "
            + (band + " · " if split else "")
            + label
            + "<br>%{customdata}<extra></extra>",
        )
    weeks = sorted(frame.Week.unique())
    fig.update_layout(
        height=320 if split else 232,
        margin=dict(l=8, r=16, t=12, b=12),
        showlegend=split and frame.Band.nunique() > 1,
        plot_bgcolor="white",
        paper_bgcolor="white",
        font_color="#526568",
        xaxis=dict(
            tickmode="array",
            tickvals=weeks,
            ticktext=[f"W{i}" for i in weeks],
            automargin=True,
        ),
        yaxis=dict(
            automargin=True,
            tickformat=(
                ",.0f"
                if metric == "Orders"
                else ",.2s" if metric in ("GMV", "Net GMV", "Total CM") else ",.2f"
            ),
            ticksuffix="%" if "%" in metric else "",
            tickprefix="₹" if "₹" in label else "",
            gridcolor="#e4e8e7",
            zeroline=True,
            zerolinecolor="#a4b6b4",
        ),
    )
    st.plotly_chart(
        fig,
        theme=None,
        width="stretch",
        key="weekly_split" if split else "weekly_overview",
    )
    if metric == "Repeat %":
        st.caption(
            "Within each week, repeat rate counts buyers with at least two deliveries in that selection."
        )


def city_bars(rates):
    peak = max(rates.abs().max(), 0.001) * 1.05
    html = ""
    for name, v in rates.items():
        color = "#e57455" if v < 0 else "#008475"
        html += f'<div class="cityrow"><span>{escape(str(name))}</span><b>{rupees(v)}</b></div><div class="track"><i style="width:{100*abs(v)/peak:.3f}%;background:{color}"></i></div>'
    st.html("<div>" + html + "</div>")


def hourly_matrix(rows, hours):
    # An hour without deliveries has no per-order margin. Preserve it as a gap.
    cells = economics_frame(rows[rows.sale], ["city", "hr"])
    cities = sorted(rows.city.dropna().unique())
    index = pd.MultiIndex.from_product([cities, hours], names=["city", "hr"])
    cells = cells.set_index(["city", "hr"]).reindex(index)
    cells["orders"] = cells.orders.fillna(0).astype(int)
    return cells.reset_index()


def show_hourly(rows, band):
    st.subheader("Contribution per order by city and hour")
    hours = HOURS[band]
    cells = hourly_matrix(rows, hours)
    st.caption(
        "All five filters apply. Choose All hours above for the full 24-hour view. Grey cells have no deliveries. Idle costs stay in totals because they have no order hour."
    )
    margins = cells.pivot(index="city", columns="hr", values="CM per order")
    counts = cells.pivot(index="city", columns="hr", values="orders")
    limit = max(1.0, float(cells["CM per order"].abs().max()))
    fig = go.Figure(
        go.Heatmap(
            x=[f"{h:02d}:00" for h in hours],
            y=margins.index.tolist(),
            z=margins.to_numpy(),
            customdata=counts.to_numpy(),
            zmin=-limit,
            zmax=limit,
            colorscale=[[0, "#bb422c"], [0.5, "#fffbeb"], [1, "#00796c"]],
            colorbar=dict(title="₹ / order", thickness=12),
            texttemplate="%{z:.2f}" if len(hours) <= 4 else None,
            hovertemplate="%{y} · %{x} IST<br>%{customdata:,} orders<br>CM per order ₹%{z:,.2f}<extra></extra>",
            hoverongaps=False,
            xgap=2,
            ygap=2,
        )
    )
    fig.update_layout(
        height=230 + 32 * len(margins),
        margin=dict(l=8, r=10, t=12, b=10),
        plot_bgcolor="#dce4e6",
        xaxis=dict(
            type="category",
            title="Placement hour (IST)",
            automargin=True,
            showgrid=False,
        ),
        yaxis=dict(autorange="reversed", automargin=True, showgrid=False),
    )
    st.plotly_chart(fig, width="stretch", theme=None)
    st.download_button(
        "Download city × hour CSV",
        cells.to_csv(index=False),
        "city-hour.csv",
        "text/csv",
    )


def refund_scenarios(rows, custom):
    total = rows.cm.sum()
    refunds = rows.refund.sum()
    orders = int(rows.sale.sum())
    cases = [
        (0, "Official contribution"),
        (22, "Goods margin reversal"),
        (100, "Full refund loss"),
    ]
    if custom not in (0, 22, 100):
        cases.append((custom, "Custom loss"))
    return pd.DataFrame(
        [
            {
                "Scenario": label,
                "Refund cost (%)": pct,
                "Refunded GMV (₹)": refunds,
                "Extra cost (₹)": refunds * pct / 100,
                "Total CM (₹)": total - refunds * pct / 100,
                "CM per order (₹)": (
                    (total - refunds * pct / 100) / orders if orders else float("nan")
                ),
            }
            for pct, label in sorted(cases)
        ]
    )


def show_refunds(rows):
    st.subheader("Refund sensitivity")
    st.caption(
        "Uses the current filters. The official formula makes no extra refund deduction. The alternatives charge 22% or 100% of refunded GMV against contribution. These assumptions leave the official results unchanged."
    )
    pct = st.slider(
        "Share of refunded GMV treated as an extra cost (%)",
        0,
        100,
        22,
        key="refund_cost",
    )
    result = refund_scenarios(rows, pct)
    pick = result.loc[result["Refund cost (%)"] == pct].iloc[0]
    st.write(
        f"At **{pct}%**, the extra cost is **{rupees(pick['Extra cost (₹)'])}**. Contribution becomes **{rupees(pick['CM per order (₹)'])} per order**."
    )
    grid(result.round(2), "refund-sensitivity")


def paid_estimate(nights, assignees, adjustment):
    # Scale orders and pre-fixed CM per assigned control user, including nonbuyers.
    # Reapply the complete operating bill once at the original footprint.
    control = nights[nights.experiment_group == "control"]
    n_control = int(assignees.loc[assignees.experiment_group == "control", "n"].sum())
    if not n_control or not control.sale.any():
        return pd.DataFrame()
    factor = assignees.n.sum() / n_control
    fixed = nights.allocated.sum()
    actual = nights.cm.sum()
    cases = [("Observed mixed policy", int(nights.sale.sum()), actual + fixed)]
    for change in ([0, adjustment] if adjustment else [0]):
        scale = factor * (1 + change / 100)
        cases.append(
            (
                "Paid only" if not change else f"Paid only ({change:+d}% volume)",
                control.sale.sum() * scale,
                (control.cm.sum() + control.allocated.sum()) * scale,
            )
        )
    return pd.DataFrame(
        [
            {
                "Policy": label,
                "Orders": orders,
                "Pre-fixed CM (₹)": before,
                "Store cost (₹)": fixed,
                "Total CM (₹)": before - fixed,
                "CM per order (₹)": (
                    (before - fixed) / orders if orders else float("nan")
                ),
                "Change vs observed (₹)": before - fixed - actual,
            }
            for label, orders, before in cases
        ]
    )


def show_paid(ledger, assignees):
    st.subheader("What if everyone paid for night delivery?")
    st.caption(
        "Separate eight-week scenario, 28 Sep – 22 Nov. The top filters do not apply. Both arms and all assigned users, including nonbuyers, are needed for this comparison."
    )
    cities = ["All cities"] + sorted(assignees.city.unique().tolist())
    choice = st.selectbox("Paid-only market", cities, key="paid_market")
    nights = ledger[ledger.band == "Night"]
    if choice != "All cities":
        nights = nights[nights.city == choice]
        assignees = assignees[assignees.city == choice]
    delta = st.slider(
        "Demand change from the paid-only estimate (%)", -50, 50, 0, 5, key="paid_shift"
    )
    estimates = paid_estimate(nights, assignees, delta)
    if estimates.empty:
        st.info("Insufficient control data for this market.")
        return
    base = estimates.iloc[1]
    st.write(
        f"With paid delivery for **{int(assignees.n.sum()):,} assigned users**, estimated night contribution is **{rupees(base['Total CM (₹)'])}**. The change from the observed policy is **{rupees(base['Change vs observed (₹)'])}**."
    )
    st.caption(
        "The estimate applies the paid control group's orders and contribution before store costs per assigned user to the selected population. It retains the full store bill. The slider adds a demand stress test at constant unit economics. These projections assume control behavior carries over to a full rollout."
    )
    grid(estimates.round(2), "paid-only")


def analysis_panel(rows, band):
    with st.container(key="analytics"):
        views = st.tabs(["City × hour", "Refund sensitivity", "Paid-only scenario"])
        with views[0]:
            show_hourly(rows, band)
        with views[1]:
            show_refunds(rows)
        with views[2]:
            show_paid(*get_data())


if section == "Operations":
    x, people = get_data()
    all_rows = x
    heading = st.container()
    with st.container(key="filters"):
        filters = st.columns(5, gap="small")
        specs = [
            ("city", "City", "All cities"),
            ("band", "Hour band", "All hours"),
            ("wk", "Week", "All weeks"),
            ("experiment_group", "Experiment group", "Both groups"),
            ("store_id", "Store drill-down", "All stores"),
        ]
        for col, (k, label, placeholder) in zip(filters, specs):
            if k == "band":
                options = list(HOURS)
            elif k == "store_id" and st.session_state.get("city", "All") != "All":
                options = ["All"] + sorted(
                    all_rows.loc[all_rows.city == st.session_state.city, k]
                    .unique()
                    .tolist()
                )
            else:
                options = ["All"] + sorted(all_rows[k].dropna().unique().tolist())

            def pretty(v, empty=placeholder, key=k):
                if v == "All":
                    return empty
                if key == "wk":
                    return f"Week {v}"
                if key == "experiment_group":
                    return str(v).replace("_", " ").title()
                return str(v)

            value = col.selectbox(
                label,
                options,
                key=k,
                format_func=pretty,
                label_visibility="collapsed",
                index=(
                    options.index("Night") if k == "band" and "Night" in options else 0
                ),
            )
            if k == "band" and value not in ("All", "Day", "Night"):
                x = x[x.hr.isin(HOURS[value])]
            elif value != "All":
                x = x[x[k] == value]
                if k in people:
                    people = people[people[k] == value]
    band = st.session_state["band"]
    period = {"Night": "night ", "Day": "day ", "All": ""}.get(band, "")
    with heading:
        left, dates, export = st.columns([5, 2.45, 1.12], vertical_alignment="center")
        left.title(
            (period + "operations").capitalize()
            if band in ("Night", "Day", "All")
            else f"Operations · {band}"
        )
        dates.markdown(
            '<div class="dates">28 Sep – 22 Nov 2026 / IST</div>',
            unsafe_allow_html=True,
        )
        export.download_button(
            "↓ Export CSV",
            economics_frame(
                x, ["city", "wk", "band", "experiment_group", "store_id"]
            ).to_csv(index=False),
            "operations.csv",
            "text/csv",
            width="stretch",
        )
    s = summary(x)
    if not s:
        st.warning(
            f"No deliveries. Operating contribution {rupees(x.cm.sum())}. Per-order metrics unavailable."
        )
        st.info("Try All hours or another store. Empty hours have no per-order margin.")
        st.stop()
    rates = (
        economics_frame(x, "city")
        .set_index("city")["CM per order"]
        .dropna()
        .sort_values(ascending=False)
    )
    losing = int((rates < 0).sum())
    lead = escape(str(rates.index[0]))
    if losing == len(rates):
        subject = (
            "All four cities"
            if len(rates) == 4
            else (lead if len(rates) == 1 else f"All {len(rates)} cities")
        )
        headline = subject + " lost money" + (" overnight." if band == "Night" else ".")
        detail = f"{lead} came closest to breaking even at {rupees(rates.iloc[0])} per order."
    else:
        headline = (
            f"{losing} of {len(rates)} cities lost money."
            if losing
            else "Every selected city covered its costs."
        )
        detail = f"{lead} led at {rupees(rates.iloc[0])} per order."
    if len(rates) == 1:
        headline = f"{lead} · {period}operations"
        detail = f"{s['Orders']:,} deliveries · Active stores {x.loc[x.sale,'store_id'].nunique()}"
    with st.container(key="feature"):
        with st.container(key="cards"):
            cols = st.columns(6, gap="small")
            cols[0].metric("Orders", f"{s['Orders']:,}")
            cols[1].metric("Gross GMV", compact(s["GMV"]), help=rupees(s["GMV"]))
            cols[2].metric("Avg. order value", rupees(s["AOV"]))
            for col, key, label in zip(
                cols[3:],
                ["Repeat %", "On time %", "Refund %"],
                ["Repeat rate", "On time", "Refund rate"],
            ):
                col.metric(label, f"{s[key]:.2f}%")
        with st.container(key="banner"):
            cm, story, total = st.columns(
                [1.32, 3.03, 1.14], vertical_alignment="center"
            )
            story.markdown(
                f'<div class="story">{headline}</div><div class="detail">{detail}</div>',
                unsafe_allow_html=True,
            )
        with cm.container(key="maincm"):
            st.metric("Contribution per order", rupees(s["CM / order"]))
        total.metric(
            "Total " + period + "contribution",
            rupees(s["Total CM"], 0),
            help=rupees(s["Total CM"]),
        )
    a, b = st.columns([1.37, 1])
    with a.container(key="weekly"):
        st.subheader("Weekly overview")
        metric = st.selectbox(
            "Weekly overview metric",
            list(WEEKLY_METRICS),
            key="overview_measure",
            format_func=WEEKLY_METRICS.get,
            label_visibility="collapsed",
        )
        weekly = weekly_frame(x)
        trend_chart(weekly, metric)
    with b.container(key="cities"):
        st.subheader(
            ("Loss" if losing == len(rates) else "Contribution") + " per order by city"
        )
        city_bars(rates)
    with st.container(key="extra"):
        a, b, c = st.columns([1, 1, 2], vertical_alignment="center")
        a.metric("Net GMV", rupees(s["Net GMV"]))
        b.metric(
            "Night share %",
            f"{s['Night share %']:.2f}%",
            help="Share within this selection. Choose All hours to compare day and night.",
        )
        c.write(
            f"**{s['Orders']/people.n.sum():.4f} orders per assigned user** across {people.n.sum():,} city and group assignees, including nonbuyers. Store filters narrow orders only."
        )
    st.caption(
        "Filters apply to Operations only. Night runs from 00:00 to 03:59 IST. Week 1 starts 28 September. Repeat counts buyers with 2+ orders in the selection."
    )
    analysis_panel(x, band)
    st.subheader("Where contribution changes")
    by = st.radio(
        "Group by",
        ["city", "store_id", "wk", "hr", "band", "experiment_group"],
        horizontal=True,
        format_func=lambda k: dict(
            city="City",
            store_id="Store",
            wk="Week",
            hr="Hour",
            band="Hour band",
            experiment_group="Experiment group",
        )[k],
    )
    d = economics_frame(x, by)
    chart(
        px.bar(
            d,
            x=by,
            y="CM per order",
            color="CM per order",
            color_continuous_scale=["#BA4429", "#F2D4A2", "#007569"],
            color_continuous_midpoint=0,
            hover_data=["orders", "CM"],
            labels={"CM per order": "CM per order (₹)"},
        )
    )
    grid(d, "economics")
    st.subheader("Weekly performance")
    detail_metric = st.selectbox(
        "Weekly measure by day and night",
        list(WEEKLY_METRICS),
        index=3,
        key="detail_measure",
        format_func=WEEKLY_METRICS.get,
    )
    detail_frame = weekly_frame(x, split=True)
    trend_chart(detail_frame, detail_metric, split=True)
    st.caption(
        "Choose All hours to compare Day and Night. Choose All weeks to see the full eight-week trend. All times are IST."
    )
    weekly_export = pd.concat([weekly, detail_frame], ignore_index=True).rename(
        columns=WEEKLY_METRICS
    )
    st.download_button(
        "Download weekly metrics CSV",
        weekly_export.to_csv(index=False),
        "weekly-operations.csv",
        "text/csv",
    )
    st.caption(
        f"Idle store cost ₹{x.loc[~x.sale,'allocated'].sum():,.0f}. Shared cost stays allocated at original store-night volume. Idle costs have no arm or hour."
    )
elif section == "Experiment":
    st.subheader("Does a fee waiver pay for itself?")
    st.write(
        "All assigned users • free minus control • 95% intervals. Conversion is a fraction. Marginal contribution excludes shared store costs."
    )
    grid(table("arms"), "arms")
    e = table("effects")
    effects = e.set_index("metric")
    combined = effects.loc["all_marginal"]
    with st.container(border=True):
        st.markdown("#### Did daytime orders offset the night loss?")
        st.write(
            f"Across day and night, estimated contribution before store costs changed by "
            f"**{rupees(combined.difference)} per assigned user** "
            f"(95% CI {rupees(combined.low)} to {rupees(combined.high)}). "
            "Daytime gains covered only part of the loss. This is an exploratory comparison."
        )
        for metric_name, label in [
            ("conversion", "Night conversion"),
            ("AOV", "Night average order value"),
        ]:
            row = effects.loc[metric_name]
            result = (
                "No clear effect detected"
                if row.low <= 0 <= row.high
                else "Increase detected" if row.low > 0 else "Decrease detected"
            )

            def unit(value):
                return (
                    f"{100*value:+.2f} pp"
                    if metric_name == "conversion"
                    else rupees(value)
                )

            st.write(
                f"**{label}** · {result}. Change {unit(row.difference)} "
                f"(95% CI {unit(row.low)} to {unit(row.high)})."
            )
        st.caption(
            "pp means percentage points. An interval containing zero leaves room for either a small gain or a small loss."
        )
    st.markdown("#### What size of change could the experiment detect?")
    if "mde_80" in effects:
        freq, margin = effects.loc["orders"], effects.loc["marginal"]
        st.write(
            f"At **80% power** and a **5% two-sided significance level**, the approximate minimum detectable changes per assigned user were **{freq.mde_80:.3f} night orders** and **{rupees(margin.mde_80)} in night contribution before store costs**."
        )
        st.write(
            f"Observed changes were {freq.difference:+.3f} orders and {rupees(margin.difference)} per assigned user. Both were larger in absolute value."
        )
        st.caption(
            "Retrospective estimate using observed user-level variability. The normal approximation multiplies each standard error by 1.960 + 0.842. This does not establish that smaller effects are absent."
        )
    else:
        st.info(
            "Run python run_pipeline.py with the updated analysis module to generate the power estimates."
        )
    st.markdown("#### What the experiment cannot tell us")
    st.markdown(
        "- Customers share riders and stores, so demand in one group could affect service in the other.\n"
        "- Eight weeks of data cannot establish long-term retention.\n"
        "- The test varied the delivery fee. It cannot predict the effect of closing stores.\n"
        "- Several outcomes were tested. Treat secondary comparisons as exploratory."
    )
    w = table("weekly")
    metric = st.selectbox("Weekly measure", w.metric.unique())
    t = w[w.metric == metric]
    chart(
        px.line(
            t,
            x="week",
            y="difference",
            markers=True,
            error_y=t.high - t.difference,
            labels={"difference": metric + " difference"},
        )
    )
    grid(e, "effects")
    grid(w, "weekly")
    st.caption(
        "Randomization checks • expected equal split, city independence and inconsistent night fees"
    )
    grid(table("integrity"), "integrity")
    st.caption(
        "AOV is gross INR per order. Other monetary values are INR per assigned user. Allocated CM is descriptive. Late minus early compares weekly order rates in weeks 5–8 versus 1–4."
    )
elif section == "Customers":
    st.subheader("Day orders before and after launch")
    st.caption(
        "Eight weeks per period • groups defined by post-launch night purchases. Self-selection prevents causal interpretation."
    )
    d = table("cohorts")
    chart(
        px.bar(
            d,
            x="segment",
            y=["before", "after"],
            barmode="group",
            labels={"value": "Day orders per user", "segment": "Night purchases"},
        )
    )
    grid(d, "cohorts")
    grid(table("cohorts_by_arm"), "customer-cohorts")
elif section == "Forecast":
    st.subheader("Four weeks beyond the data cutoff")
    d = table("daily")
    d["start"] = pd.to_datetime(d.dt).dt.to_period("W").dt.start_time
    h = d.groupby("start").y.sum().reset_index()
    f = table("forecast")
    fig = px.line(
        h,
        x="start",
        y="y",
        markers=True,
        labels={"y": "Night deliveries", "start": "Week beginning"},
    )
    fig.add_scatter(
        x=f.start,
        y=f.demand,
        name="Forecast",
        error_y=dict(
            array=f.high - f.demand, arrayminus=f.demand - f.low, symmetric=False
        ),
    )
    chart(fig)
    st.caption(
        "Observed weekly deviations give an indicative range only. Validation errors are orders per day."
    )
    grid(f, "forecast")
    grid(table("validation"), "validation")
elif section == "Ask the data":
    st.subheader("Ask the data")
    from src.chat import ask, examples

    st.caption(
        "Full study • local language search across 12 verified questions. Try “worst city by margin”."
    )
    with st.expander("Supported questions"):
        st.write([x.split("|")[0] for x in examples])
    q = st.chat_input("Ask about Zippto")
    if q:
        get_data()
        ans = ask(q)
        if ans:
            i, sql, result, note = ans
            st.write(f"Q{i} · " + table("answers").question.iloc[i - 1])
            st.dataframe(result, hide_index=True)
            st.write(note)
            st.code(sql, language="sql")
        else:
            st.warning("Unsupported or ambiguous. Try a supported question.")
else:
    st.subheader("Reproduce the decision")
    st.download_button(
        "Analytical report with CFO memo",
        (ROOT / "reports/Night-Owl.pdf").read_bytes(),
        "Night-Owl.pdf",
    )
    st.download_button(
        "CFO memo only",
        (ROOT / "reports/CFO.pdf").read_bytes(),
        "CFO.pdf",
        "application/pdf",
    )
    grid(table("answers"), "answers")
    grid(table("quality"), "quality")
    st.markdown((ROOT / "docs/verification.md").read_text(encoding="utf8"))
