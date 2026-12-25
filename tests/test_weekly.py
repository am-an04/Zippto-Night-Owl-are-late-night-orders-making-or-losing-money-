import json
import numpy as np
from streamlit.testing.v1 import AppTest
from src.build import ROOT
from src.dashboard import load, summary


def test_hour_filter_and_weekly_series():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    x, _ = load()

    def choose(k, v):
        app.selectbox(key=k).select(v).run()
        assert not app.exception

    choose("band", "00:00–01:59")
    assert app.metric[0].value == f"{int(x[x.hr.isin([0,1])].sale.sum()):,}"
    choose("band", "01:00–01:59")
    assert app.metric[0].value == f"{int(x[x.hr==1].sale.sum()):,}"
    choose("band", "04:00–04:59")
    assert len(app.warning) == 1
    choose("band", "All")

    def traces(index):
        return json.loads(app.get("plotly_chart")[index].proto.spec)["data"]

    baseline = [summary(g) for _, g in x.groupby("wk")]
    for m in [
        "Orders",
        "GMV",
        "AOV",
        "CM / order",
        "On time %",
        "Repeat %",
        "Net GMV",
        "Total CM",
        "Refund %",
    ]:
        choose("overview_measure", m)
        np.testing.assert_allclose(traces(0)[0]["y"], [r[m] for r in baseline])
    choose("detail_measure", "Repeat %")
    assert len(traces(-1)) == 2
    for trace in traces(-1):
        expected = [
            summary(g)["Repeat %"] for _, g in x[x.band == trace["name"]].groupby("wk")
        ]
        np.testing.assert_allclose(trace["y"], expected)
