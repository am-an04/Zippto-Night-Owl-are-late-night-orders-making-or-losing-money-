"""Paginated report. Numeric exhibits come from the checked output files."""

from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import simpleSplit
from reportlab.lib.colors import HexColor
import pandas as pd
from .build import ROOT, OUT

navy = "#152F48"
green = "#006B61"
rust = "#AE3925"


def read(name):
    return pd.read_csv(OUT / (name + ".csv"), keep_default_na=False, na_values=[""])


class Book:
    def __init__(self, name):
        self.c = Canvas(str(ROOT / "reports" / name), pagesize=(595, 842))
        self.c.setTitle("Zippto | Night Owl decision review")
        self.n = 0

    def box(self, x, y, w, h, color):
        self.c.setFillColor(HexColor(color))
        self.c.rect(x, y, w, h, stroke=0, fill=1)

    def line(self, x, y, s, size=10, font="Helvetica", color=navy):
        assert x + self.c.stringWidth(str(s), font, size) < 578, s
        self.c.setFillColor(HexColor(color))
        self.c.setFont(font, size)
        self.c.drawString(x, y, str(s))

    def page(self, tag, title):
        if self.n:
            self.c.showPage()
        self.n += 1
        self.box(0, 788, 595, 54, navy)
        self.line(
            40,
            808,
            "ZIPPTO    /    NIGHT OWL                                      "
            + tag.upper(),
            10,
            "Helvetica-Bold",
            "#FFFFFF",
        )
        self.line(40, 745, title, 23, "Helvetica-Bold")
        self.box(40, 42, 515, 1, green)
        self.line(
            40,
            25,
            "OPERATING REVIEW     /     28 SEP - 22 NOV 2026     /     IST     /     INR",
            8,
        )
        self.line(530, 25, f"{self.n:02}", 9, "Helvetica-Bold")
        self.y = 710

    def p(self, s, size=11, bold=False, color=navy, mono=False):
        font = "Courier" if mono else ("Helvetica-Bold" if bold else "Helvetica")
        for line in simpleSplit(s, font, size, 510):
            self.line(40, self.y, line, size, font, color)
            self.y -= size * 1.37
        self.y -= 8
        assert self.y > 38, (self.n, self.y, s)

    def h(self, s):
        self.p(s, 13, True, green)

    def table(self, headers, rows, widths):
        for i, row in enumerate([headers] + list(rows)):
            self.box(
                40,
                self.y - 6,
                515,
                21,
                green if i == 0 else ("#E9F1F2" if i % 2 else "#F5F7F9"),
            )
            x = 46
            for s, w in zip(row, widths, strict=True):
                font = "Helvetica-Bold" if not i else "Helvetica"
                assert self.c.stringWidth(str(s), font, 9) < w - 3, (s, w)
                self.line(x, self.y, s, 9, font, "#FFFFFF" if not i else navy)
                x += w
            self.y -= 21
        self.y -= 14


def render():
    (ROOT / "reports").mkdir(exist_ok=True)
    t = read("total").set_index("band")
    n = t.loc["Night"]
    d = t.loc["Day"]
    city = read("sensitivity").sort_values("cm_each", ascending=False)
    e = read("effects").set_index("metric")
    w = read("weekly").query("metric=='orders'")
    a = read("answers")

    def memo(b):
        b.page("01    CFO memo", "Restrict nights and end the blanket waiver")
        b.p(
            "Keep a paid pilot in Bengaluru and Mumbai. Consolidate or pause Hyderabad and Gurugram where store costs can actually be avoided. Freeze expansion until each pilot covers its own nightly cost.",
            13,
            True,
        )
        b.h("1   The store bill turns a positive order into a loss")
        b.p(
            f"Across {int(n.orders):,} night deliveries, contribution before store costs was INR {n.before_fixed:,.0f}. Staffing and operating stores cost INR {n.store_cost:,.0f}. The resulting loss was INR {-n.margin:,.0f} over eight weeks, or INR {-n.cm_each:.2f} per order. Day earned INR {d.cm_each:.2f} per order."
        )
        b.table(
            ["City", "Orders", "CM / order", "Orders / night*", "Break-even*"],
            [
                [
                    r.city,
                    r.orders,
                    f"{r.cm_each:.2f}",
                    f"{r.demand:.1f}",
                    f"{r.break_even_orders_per_night:.1f}",
                ]
                for r in city.itertuples()
            ],
            [119, 75, 95, 116, 110],
        )
        b.p(
            "* Per enabled store at observed basket, cost and fee mix. Paid-only demand could differ.",
            9,
        )
        b.h("2   The waiver bought frequency at a loss")
        b.p(
            f"Night orders per assigned user rose {e.loc['orders','lift_pct']:.2f}%. Before store costs, the waiver reduced estimated night contribution by INR {-e.loc['marginal','difference']:.2f} per assigned user. Including daytime orders, the estimated loss was still INR {-e.loc['all_marginal','difference']:.2f} per assigned user. The weekly lift fell from {w.lift_pct.iloc[0]:.1f}% to {w.lift_pct.iloc[-1]:.2f}%. There is little case for a permanent subsidy."
        )
        b.h("3   Repeat buying does not settle the growth question")
        b.p(
            f"{a.answer.iloc[7]}% of night buyers returned within the window. Repeat buyers placed slightly fewer daytime orders after launch. We cannot infer what they would have done without night service."
        )
        b.h("Decision gate and risks")
        b.p(
            "Test fewer open stores against comparable catchments for four weeks. Track contribution per store-night, total customer contribution, daytime displacement, refunds and punctuality. Expand only after positive fully loaded contribution with stable service. Closing stores can divert customers and may save little if operating costs are committed."
        )

    m = Book("CFO.pdf")
    memo(m)
    m.c.save()
    b = Book("Night-Owl.pdf")
    memo(b)
    b.page("02    Evidence base", "From transactions to delivered orders")
    q = read("quality").set_index("issue").n
    b.p(
        "The question is whether midnight delivery earns enough to support open stores and whether waiving the fee creates valuable habits. The source is the official v1.1 extract, 3 August through 22 November. Launch splits two equal eight-week windows."
    )
    b.table(
        ["Stage", "Removed or split", "Rows left"],
        [
            ["Source ledger", "-", f"{q.raw:,}"],
            [
                "Unique transaction IDs",
                f"{q.duplicate_IDs_removed:,}",
                f"{q.after_dedup:,}",
            ],
            ["Exclude tests", f"{q.tests_removed:,}", f"{q.after_tests:,}"],
            [
                "Separate cancellations",
                f"{q.cancelled:,}",
                f"{q.after_tests-q.cancelled:,}",
            ],
            ["Link refund credits", f"{q.refunds:,}", f"{q.delivered:,}"],
        ],
        [250, 150, 115],
    )
    b.h("Normalize before deciding what is a copy")
    b.p(
        f"{q.UTC:,} legacy POS rows have a Z suffix. Add 330 minutes once. App wall times are already local. Classify 00:00 inclusive to 04:00 exclusive by original placement. Trim whitespace, fold case and map BLR/Bangalore, Bombay, Hyd and Gurgaon. {q.city_changes_raw:,} raw city labels changed."
    )
    b.p(
        f"Only {q.exact_copies:,} rows were exact copies. The other {q.duplicate_IDs_removed-q.exact_copies:,} repeat rows agreed after normalizing clock and city and excluding source metadata. Stop on any remaining conflict. Count copies before excluding tests."
    )
    b.h("Separate a payment reversal from another delivery")
    b.p(
        f"Strip the -R suffix only on refund IDs. All credits match sales and stay within original GMV. Sum by parent before the join. Even the {q.refunds_after_window} refunds dated after the sales window follow their original sale. They never create another operating night."
    )
    b.p(
        f"All {q.customers_missing} missing customer references were raw tests. All {q.discount_above_positive_GMV} positive rows with excessive discounts were tests. No unmatched live dimensions. {q.missing_duration:,} missing durations occur outside deliveries. Keep {q.missing_promo:,} blank promo fields as unknown or unused."
    )
    b.page("03    Economics", "Night economics by market")
    b.table(
        ["INR per order", "Day", "Night"],
        [
            [label, f"{d[k]/d.orders:,.2f}", f"{n[k]/n.orders:,.2f}"]
            for label, k in [
                ("Gross merchandise value", "gross"),
                ("Discount", "discounts"),
                ("Delivery fee", "fees"),
                ("Revenue", "rev"),
                ("Rider cost", "riders"),
                ("Packaging", "packaging"),
                ("Store cost", "store_cost"),
                ("Contribution", "margin"),
            ]
        ],
        [260, 135, 120],
    )
    b.p(
        "Goods yield 22% of gross GMV after discounts. Add fees, then subtract hourly rider cost and INR 7 packaging. Refunds reduce net GMV and determine refund rate. The supplied revenue formula does not deduct them again."
    )
    b.p(
        f"Cross 16 enabled stores with 56 dates. Allocate INR 2,300 per store-night equally across its orders. Keep a cost-only row when empty. Observed empty nights: {int(n.idle)}. This keeps idle cost in the numerator without increasing deliveries."
    )
    b.h("Can volume alone close the gap?")
    b.table(
        ["City", "Day CM/order", "Night CM/order", "Night CM", "At +20% volume"],
        [
            [
                r.city,
                f"{read('city_band').query('city==@r.city and band==\"Day\"').cm_each.iloc[0]:.2f}",
                f"{r.cm_each:.2f}",
                f"{r.margin:,.0f}",
                f"{1.2*r.before_fixed-r.cost:,.0f}",
            ]
            for r in city.itertuples()
        ],
        [103, 92, 100, 92, 128],
    )
    b.p(
        f"At unchanged mix, the network needs {(n.store_cost/n.before_fixed-1)*100:.1f}% more night volume to break even. A 20% cut in fixed costs alone would leave INR {n.before_fixed-.8*n.store_cost:,.0f} contribution. These are scenarios, not forecasts."
    )
    b.p(
        "Gurugram has the largest total loss. Hyderabad loses the most per order. A smaller footprint can help only if remaining stores absorb enough demand without unacceptable delays."
    )
    b.page("04    Experiment", "Free delivery raises orders and lowers margin")
    integrity = read("integrity").iloc[0]
    arms = read("arms")
    b.p(
        f"Randomized at customer level on 28 September. Control {arms.assigned.iloc[0]:,}, free {arms.assigned.iloc[1]:,}. All assignments unique and complete. Chi-square checks against 50:50 (p={integrity.srm_p:.3f}) and city independence (p={integrity.city_p:.3f}) show no clear imbalance. Night fees were INR 25 vs zero with {int(integrity.wrong_fees)} exceptions."
    )

    def row(k, label, mul=1):
        r = e.loc[k]
        return [
            label,
            *[f"{v*mul:.3f}" for v in [r.control, r.free, r.difference]],
            f"{r.low*mul:.3f} to {r.high*mul:.3f}",
            f"{r.p:.3f}" if r.p >= 0.001 else "<0.001",
        ]

    b.table(
        ["Measure", "Control", "Free", "Change", "95% CI on change", "p"],
        [
            row("baseline", "Prior orders"),
            row("baseline_spend", "Prior GMV"),
            row("conversion", "Buyers (%)", 100),
            row("orders", "Orders"),
            row("AOV", "AOV"),
            row("gross", "GMV"),
            row("marginal", "CM pre-fixed"),
            row("allocated_cm", "CM allocated"),
            row("all_marginal", "Day + night CM*"),
        ],
        [105, 68, 68, 65, 146, 63],
    )
    b.p(
        "All monetary amounts are INR. Night outcomes per assigned user including zeros, except gross AOV per order. Conversion change in percentage points. *Combined post-launch contribution before shared fixed cost.",
        9,
    )
    b.h("What changed?")
    b.p(
        f"Night frequency rose. The waiver gave up INR {-e.loc['fees','difference']:.2f} per user in fees. Extra goods margin after variable costs recovered only INR {e.loc['marginal','difference']-e.loc['fees','difference']:.2f}. No clear effect was detected on conversion or night AOV. Both intervals include zero.",
        10,
    )
    b.h("Statistical design and sensitivity")
    b.p(
        "Two-sided Welch tests compare assigned users. AOV uses customer-level influence values to account for repeated orders. Allocated contribution is descriptive because order volume determines each group's share of store costs.",
        10,
    )
    b.p(
        f"At 80% power and 5% two-sided significance, approximate minimum detectable changes per user were {e.loc['orders','mde_80']:.3f} night orders and INR {e.loc['marginal','mde_80']:.2f} of night contribution before store costs. Both observed changes exceeded these estimates. This retrospective calculation uses observed standard errors.",
        10,
    )
    b.h("Limits of the experiment")
    b.p(
        "Shared riders and stores could affect both groups. Eight weeks cannot establish lasting habits. The experiment varied fees and cannot estimate the effect of closing stores. Treat secondary comparisons, including combined contribution, as exploratory.",
        10,
    )
    b.page("05    Retention", "The initial demand lift fades")
    b.table(
        ["Week", "Control", "Free", "Lift %", "Difference", "95% interval"],
        [
            [
                r.week,
                f"{r.control:.4f}",
                f"{r.free:.4f}",
                f"{r.lift_pct:.2f}",
                f"{r.difference:.4f}",
                f"{r.low:.4f} to {r.high:.4f}",
            ]
            for r in w.itertuples()
        ],
        [55, 75, 75, 75, 85, 150],
    )
    r = e.loc["late_minus_early"]
    b.p(
        f"Night orders per assignee per week. Comparing weeks 5-8 with weeks 1-4 within each user, the free-minus-control gap changed by {r.difference:.4f} (95% CI {r.low:.4f} to {r.high:.4f}). This supports fading effects. It cannot distinguish novelty from other time-varying causes."
    )
    b.h("Do night buyers also shop more in the day?")
    b.table(
        [
            "Night orders",
            "Users",
            "Day before",
            "Day after",
            "Change",
            "GMV before / after",
        ],
        [
            [
                r.segment,
                f"{r.users:,}",
                f"{r.before:.3f}",
                f"{r.after:.3f}",
                f"{r.change:+.3f}",
                f"{r.spend_before:.0f} / {r.spend_after:.0f}",
            ]
            for r in read("cohorts").itertuples()
        ],
        [97, 71, 78, 74, 70, 125],
    )
    b.p(
        "Each comparison covers eight weeks of daytime orders per assigned customer, including inactivity. Repeat night buyers were already frequent shoppers. Their daytime spending slipped. Selecting cohorts on purchases after launch creates selection bias."
    )
    r = e.loc["day_change"]
    b.p(
        f"The randomized waiver increased the change in daytime order counts by {r.difference:.3f} per assignee (95% CI {r.low:.3f} to {r.high:.3f}). Daytime spillover remains uncertain. Repeat within this window is not long-term retention. Later adopters have less time to repeat."
    )
    b.page("06    Planning", "Plan for the current footprint only")
    b.p(
        "Forecast origin is 22 November, the last observed sales date. These are the next four dataset weeks. They are not live December observations."
    )
    b.table(
        ["Week starting", "Night deliveries", "Low scenario", "High scenario"],
        [
            [r.start, round(r.demand), round(r.low), round(r.high)]
            for r in read("forecast").itertuples()
        ],
        [140, 135, 120, 120],
    )
    b.h("Backtest on future weeks only")
    b.table(
        ["Candidate", "MAE / day", "RMSE / day"],
        [
            [r.model, f"{r.MAE:.2f}", f"{r.RMSE:.2f}"]
            for r in read("validation").itertuples()
        ],
        [245, 135, 135],
    )
    b.p(
        "Train on the first 28, 35, 42 and 49 daily totals, each time predicting the next seven days. Pick the lowest mean absolute error and refit on 56 days. Additive seasonal exponential smoothing learns a seven-day cycle without trend, so weekly totals repeat."
    )
    b.p(
        "Scenario bands use the 2.5th and 97.5th percentiles of 10,000 resamples of centered weekly totals. Only eight weeks inform the range. Treat it as a historical stress range, not calibrated coverage. One-week validation cannot establish four-week accuracy."
    )
    b.h("Operating limits")
    b.p(
        "The model has no price, holiday or closure response. Reforecast after changing fees or coverage. Compare actual orders against plan weekly and track error by city before staffing shifts."
    )
    b.h("Dashboard and AI review")
    b.p(
        "Operations filters city, band, week, arm and store. Experimental and forecast views preserve their study populations. Local text retrieval selects one reviewed SQL query. AI initially missed trailing spaces on city aliases. Dimension checks exposed 20,665 store mismatches. Trimming restored agreement. Independent pandas checks reproduce all twelve SQL results."
    )
    for start, end in [(0, 4), (4, 8), (8, 11), (11, 12)]:
        b.page(
            "Appendix    /    Answer table",
            (
                f"Business questions {start+1} to {end}"
                if end > start + 1
                else "Business question 12"
            ),
        )
        b.p(
            "Post = 28 Sep to 22 Nov. Each query passed a separate pandas calculation from the original ZIP.",
            9,
        )
        for r in a.iloc[start:end].itertuples():
            b.p(f"{r.Q:02}   {r.question}", 10, True)
            b.p(r.answer, 11, True, green)
            b.p(r.meaning, 9)
            b.p(r.sql, 8, mono=True)
            b.y -= 9
        if start == 11:
            b.h("Why the denominator matters")
            b.p(
                "The left join keeps all assigned users. The night condition belongs in the join. Moving it into a WHERE clause would remove nonbuyers. Count matched order IDs to give those users zero orders."
            )
            b.p(
                "The raw audit table records excess IDs before exclusions and every Z timestamp. Build the facts and ledger using sql/build.sql through run_pipeline.py before running sql/questions.sql."
            )
    b.c.save()
