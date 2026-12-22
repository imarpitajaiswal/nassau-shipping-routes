"""Streamlit dashboard for the Nassau Candy route case."""

import json
from geography import boundaries
from html import escape
import streamlit as st
import altair as alt
from routes import ROOT, sites, ref, read_case, basis, summarise, rankings, MODES
import pandas as pd
import numpy as np

st.set_page_config(page_title="Nassau · Dispatch routes", layout="wide", page_icon="↗")
st.markdown(
    """<style>
.block-container{max-width:1480px;padding-top:4.3rem;padding-bottom:3rem}
h1,h2,h3{letter-spacing:-.03em}
[data-testid="stSidebar"] [data-testid="stSidebarContent"]{padding-top:0}
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{padding-top:2rem}
[data-testid="stMetric"]{background:white;border:1px solid #dce4e1;border-radius:10px;padding:14px 16px;min-height:112px;}
[data-testid="stMetricValue"]{font-variant-numeric:tabular-nums;font-weight:600;letter-spacing:-.04em}
.kick{font-size:12px;font-weight:750;letter-spacing:.14em;color:#00685e;text-transform:uppercase}
.hero{font-weight:750;font-size:clamp(29px,3vw,46px);line-height:1.17;letter-spacing:-.048em;margin:.38rem 0 .8rem}
.note{border-left:4px solid #cc7239;background:#fff2e0;margin-bottom:12px;padding:13px 18px;color:#6a3514;line-height:1.45;font-size:15px}
.tip{border-left:4px solid #087e71;padding:10px 16px;background:#e8f3ef;color:#134d49;line-height:1.48}
button[data-baseweb="tab"] p{font-size:15px;font-weight:600}
[data-testid="stCaptionContainer"] p{font-size:.88rem}
</style>""",
    unsafe_allow_html=True,
)
teal = "#00746A"
orange = "#C46034"
navy = "#164459"


@st.cache_data
def load():
    return read_case(), json.loads((ROOT / "data/states-10m.json").read_text())


x, geo = load()


def msg(text, cls="tip"):
    st.markdown(
        '<div class="' + cls + '">' + escape(text) + "</div>", unsafe_allow_html=True
    )


def table(d, cols=None, rows=8):
    view = d if cols is None else d[cols]
    names = {
        "Mean": "Mean days",
        "SD": "SD · days",
        "Rate": "Above %",
        "Above": "Above",
        "Cost / unit": "Mfg. / unit",
        "P90": "P90 days",
        "Gap": "Recorded gap",
        "Scenario": "Scenario days",
        "Ordered": "Order date",
    }
    fmt = {
        k: st.column_config.NumberColumn(
            names.get(k, k), format="%.2f" if k not in ["Rate", "Score"] else "%.1f"
        )
        for k in (
            "Mean",
            "SD",
            "Rate",
            "Score",
            "Cost / unit",
            "Median",
            "P90",
            "Cost",
            "Days",
        )
        if k in view
    }
    if "Ordered" in view:
        fmt["Ordered"] = st.column_config.DateColumn("Order date", format="DD MMM YYYY")
    if "Above" in view:
        fmt["Above"] = st.column_config.NumberColumn("Above", format="%d")
    st.dataframe(
        view,
        hide_index=True,
        use_container_width=True,
        column_config=fmt,
        height=min(rows, len(view)) * 35 + 38,
    )


def draw(chart, ht=270):
    st.altair_chart(
        chart.properties(height=ht)
        .configure_view(strokeWidth=0)
        .configure_axis(
            gridColor="#e4eae7",
            labelColor="#38535b",
            labelFontSize=12,
            titleColor="#435e65",
            titleFontWeight="normal",
        )
        .configure(background="transparent"),
        use_container_width=True,
        theme=None,
    )


def bars(d, dim, met, desc, color=teal, ht=225):
    data = d[d[met].notna()].copy()
    if data.empty:
        st.caption("No screened intervals. Volume is still available.")
        return
    chart = alt.Chart(data).encode(
        y=alt.Y(dim + ":N", title=None, sort="-x", axis=alt.Axis(labelLimit=195)),
        x=alt.X(
            met + ":Q",
            title=desc,
            scale=alt.Scale(domain=[0, max(1, float(data[met].max()) * 1.22)]),
        ),
        tooltip=[dim, "Orders", "Mean:Q", "Above", "Rate"],
    )
    draw(
        chart.mark_bar(color=color, cornerRadiusEnd=4, size=19)
        + chart.mark_text(align="left", dx=6, color=navy, fontSize=13).encode(
            text=alt.Text(
                met + ":Q", format=",.0f" if met in ["Orders", "Above"] else ".2f"
            )
        ),
        ht,
    )


def heat(a, attr):
    # Embed US Atlas so the map also works with the browser offline.
    by_name = json.loads(
        a.set_index("State")[["Orders", "Mean", "Rate", "Above"]].to_json(
            orient="index"
        )
    )
    vals = [dict(feat, **by_name.get(feat["State"], {})) for feat in boundaries(geo)]
    states = alt.Data(values=vals)
    chart = (
        alt.Chart(states)
        .mark_geoshape(stroke="white", strokeWidth=1)
        .encode(
            color=alt.condition(
                "isValid(datum." + attr + ")",
                alt.Color(
                    attr + ":Q",
                    scale=alt.Scale(
                        range=(
                            ["#d6ece8", "#65bcb4", "#0d776e", "#073e4b"]
                            if attr == "Orders"
                            else ["#c6e5df", "#f3dc9e", "#e68b54", "#a73d25"]
                        )
                    ),
                    legend=alt.Legend(orient="bottom", title=attr),
                ),
                alt.value("#e6ebe9"),
            ),
            tooltip=[
                alt.Tooltip("State:N", title="Destination"),
                alt.Tooltip("Orders:Q", format=",.0f"),
                alt.Tooltip("Mean:Q", format=".2f", title="Mean days"),
                alt.Tooltip("Rate:Q", format=".1f", title="Above %"),
            ],
        )
    )
    fg = sites[sites.Factory.isin(q.Factory)]
    pins = (
        alt.Chart(fg)
        .mark_circle(
            color="#072c42", stroke="white", strokeWidth=1.8, size=130, opacity=1
        )
        .encode(
            longitude="Longitude:Q",
            latitude="Latitude:Q",
            tooltip=["Factory:N", "Latitude:Q", "Longitude:Q"],
        )
    )
    draw((chart + pins).project("albersUsa"), 365)


def metrics(boxes):
    for dest, (name, v) in zip(st.columns(len(boxes)), boxes):
        dest.metric(name, v)


def dec(v, suffix="", precision=2):
    return "—" if pd.isna(v) else f"{v:,.{precision}f}" + suffix


def reset():
    for key in list(st.session_state):
        if key != "reset":
            del st.session_state[key]


with st.sidebar:
    st.markdown(
        "<div class=kick>Nassau Candy Distributor</div>", unsafe_allow_html=True
    )
    st.subheader("Route filters")
    st.button("Reset filters", on_click=reset, key="reset", use_container_width=True)
    country = st.selectbox(
        "Destination country", ["United States", "Canada"], key="country"
    )
    kind = st.selectbox(
        "Timing view",
        ["Scenario", "Recorded", "Screened"],
        format_func=lambda k: {
            "Scenario": "Scenario · assumed offset",
            "Recorded": "Recorded · date audit",
            "Screened": "Screened · 0 to 30 days",
        }[k],
        key="basis",
    )
    dates = st.date_input(
        "Order dates",
        (x.Ordered.min().date(), x.Ordered.max().date()),
        min_value=x.Ordered.min().date(),
        max_value=x.Ordered.max().date(),
        format="DD/MM/YYYY",
        key="period",
    )
    level = st.radio(
        "Route destination", ["State", "Region"], horizontal=True, key="level"
    )
    q = x[x.Country.eq(country)]
    for field, label in [
        ("Region", "Region"),
        ("State", "State / province"),
        ("Factory", "Factory"),
        ("Product", "Product"),
        ("Mode", "Ship mode"),
    ]:
        picks = st.multiselect(
            label, sorted(q[field].unique()), placeholder="All", key=field
        )
        if picks:
            q = q[q[field].isin(picks)]
    limit = st.slider(
        "Flag gaps above (days)",
        0,
        1650 if kind == "Recorded" else 30,
        1274 if kind == "Recorded" else 5,
        key="limit" + kind,
    )
    minimum = st.slider("Minimum orders to rank", 1, 150, 30, key="minimum")
    st.caption(
        "The threshold is a review rule. No contractual dispatch target was supplied."
    )
if len(dates) != 2:
    st.info("Choose the end of the order-date range.")
    st.stop()
q = basis(q[q.Ordered.between(*map(pd.Timestamp, dates))], kind)
st.markdown(
    '<div class="kick">Nassau &nbsp; / &nbsp; Distribution analytics &nbsp; • &nbsp; '
    + country
    + '</div><div class="hero">Shipping route efficiency</div>',
    unsafe_allow_html=True,
)
if q.empty:
    st.info("No records match these filters. Widen the date range or reset filters.")
    st.stop()
if kind == "Scenario":
    msg(
        "Scenario only  ·  All recorded gaps are 904–1,642 days. This view restores the reference order year and assumes a 2,000-day offset. Actual dispatch speed and arrival times are unverified.",
        "note",
    )
elif kind == "Screened":
    msg(
        "No recorded gaps pass the 0–30 day plausibility screen. Volumes remain available. Dashes mean there is no timing evidence.",
        "note",
    )
else:
    msg(
        "Date audit  ·  These are literal ship minus order dates. Every gap is unusually long. Do not use them for service ratings.",
        "note",
    )
g = summarise(q, ["Factory", level], limit)
fast, slow = rankings(g, minimum)
valid = q.Days.dropna()
avg = valid.mean()
metrics(
    [
        ("Order IDs", f"{len(q):,}"),
        ("Routes", str(len(g))),
        ("Mean gap", dec(avg, " d")),
        ("Above " + str(limit) + " days", dec(100 * valid.gt(limit).mean(), "%", 1)),
    ]
)
st.caption(
    f"{q.Lines.sum():,} product lines   /   {len(valid):,} timed IDs   /   {kind}   /   Factory → {level.lower()}   /   {min(dates):%d %b %Y} – {max(dates):%d %b %Y}"
)
overview, mapping, modes, detail, quality = st.tabs(
    ["Overview", "Geography", "Ship modes", "Route detail", "Data audit"]
)
with overview:
    left, right = st.columns([1.12, 1], gap="large")
    with left:
        st.subheader("Factory volume")
        bars(
            summarise(q, "Factory", limit),
            "Factory",
            "Orders",
            "Distinct order IDs",
            teal,
            208,
        )
    with right:
        st.subheader("Regional comparison")
        bars(
            summarise(q, "Region", limit),
            "Region",
            "Mean" if len(valid) else "Orders",
            "Mean gap in days" if len(valid) else "Distinct order IDs",
            orange,
            208,
        )
    st.subheader("Route leaderboard")
    elig = g[g.Timed >= minimum]
    st.caption(
        f"{len(elig)} of {len(g)} routes have at least {minimum} timed orders. Rank uses the unrounded mean. Short lists may overlap. The score falls from 100 at zero days to 0 at seven days."
    )
    show = st.radio(
        "Ranking",
        ["Fastest 10", "Slowest 10", "All routes"],
        horizontal=True,
        label_visibility="collapsed",
        key="leaders",
    )
    chosen = {"Fastest 10": fast, "Slowest 10": slow, "All routes": g}[show]
    cols = ["Factory", level, "Orders", "Mean", "SD", "P90", "Above", "Rate", "Score"]
    if chosen.empty:
        st.info(
            "No routes meet the timing and size criteria. Select All routes for counts."
        )
    else:
        table(chosen, cols, 10)
    exp = g.copy()
    exp.insert(0, "Timing basis", kind)
    exp["Threshold days"] = limit
    st.download_button(
        "Download all filtered routes",
        exp.to_csv(index=False, float_format="%.4f"),
        f"nassau-{kind}-{level}.csv",
        "text/csv",
    )
    st.subheader("Monthly order mix")
    monthly = (
        q.groupby([q.Ordered.dt.strftime("%Y-%m").rename("Month"), "Mode"])
        .size()
        .reset_index(name="Orders")
    )
    draw(
        alt.Chart(monthly)
        .mark_bar()
        .encode(
            x=alt.X(
                "Month:O",
                title="Supplied order month",
                axis=alt.Axis(labelAngle=-50),
            ),
            y=alt.Y("Orders:Q", title="Order IDs"),
            color=alt.Color(
                "Mode:N",
                scale=alt.Scale(
                    domain=MODES, range=["#e7b154", "#ca643a", "#55a99a", "#15495d"]
                ),
                legend=alt.Legend(orient="bottom"),
            ),
            tooltip=["Month:O", "Mode", "Orders"],
        ),
        200,
    )
with mapping:
    st.subheader("Destination exposure")
    by = summarise(q, "State", limit)
    m = st.radio(
        "Map metric",
        ["Orders", "Mean", "Rate", "Above"] if len(valid) else ["Orders"],
        format_func=lambda z: {
            "Mean": "Mean days",
            "Rate": "Above threshold %",
            "Orders": "Order volume",
            "Above": "Flagged orders",
        }[z],
        horizontal=True,
        key="heat",
    )
    if country == "United States":
        heat(by, m)
        st.caption(
            "Dark dots mark factories serving the selection. Unshaded states have no matching data. Geometry from US Atlas, based on US Census boundaries."
        )
    else:
        bars(by, "State", m, m, teal, 320)
    st.subheader("High-volume destinations to review")
    cutoff = by.Orders.quantile(0.75)
    flagged = by[(by.Orders >= cutoff) & (by.Mean > avg)].sort_values(
        ["Above", "Orders"], ascending=False
    )
    st.caption(
        "Review states at or above the 75th volume percentile with a mean above the weighted selection mean. This screen cannot establish congestion."
    )
    if len(flagged):
        table(flagged, ["State", "Orders", "Mean", "P90", "Above", "Rate"])
    else:
        st.info("No destination clears both review conditions.")
    st.markdown("#### All destinations")
    table(
        by.sort_values(m, ascending=False),
        ["State", "Orders", "Mean", "SD", "P90", "Above", "Rate"],
        10,
    )
with modes:
    st.subheader("Shipping method comparison")
    msg(
        "Cost is manufacturing cost per unit. Freight charges, contracted transit times and delivery scans are missing. A faster service cannot be priced from these fields."
    )
    mm = summarise(q, "Mode", limit)
    bars(
        mm,
        "Mode",
        "Mean" if len(valid) else "Orders",
        "Mean gap in days" if len(valid) else "Orders",
        teal,
        200,
    )
    table(
        mm,
        [
            "Mode",
            "Orders",
            "Mean",
            "Median",
            "SD",
            "P90",
            "Above",
            "Rate",
            "Cost / unit",
        ],
    )
    st.markdown("#### Standard and expedited services")
    table(
        summarise(
            q.assign(
                Service=np.where(q.Mode.eq("Standard Class"), "Standard", "Expedited")
            ),
            "Service",
            limit,
        ),
        ["Service", "Orders", "Mean", "P90", "Above", "Rate", "Cost / unit"],
    )
    st.caption(
        "Expedited groups Same Day, First Class and Second Class for comparison. It is an analytical grouping."
    )
    st.markdown("#### Route results by mode")
    table(
        summarise(q, ["Factory", level, "Mode"], limit),
        ["Factory", level, "Mode", "Orders", "Mean", "SD", "Rate"],
        8,
    )
with detail:
    st.subheader("Trace a route")
    labels = g.Factory + " → " + g[level]
    route = st.selectbox("Factory and destination", labels.tolist(), key="pick")
    row = g.loc[labels.eq(route)].iloc[0]
    part = q[(q.Factory == row.Factory) & (q[level] == row[level])].sort_values(
        ["Ordered", "Ticket"]
    )
    metrics(
        [
            ("Orders", int(row.Orders)),
            ("Mean days", dec(row.Mean)),
            ("Std. deviation", dec(row.SD)),
            ("Above threshold", dec(row.Rate, "%", 1)),
        ]
    )
    if row.Orders < minimum:
        st.caption(
            "This route falls below your ranking floor. Treat the mean as exploratory."
        )
    table(
        summarise(part, "State", limit),
        ["State", "Orders", "Mean", "Median", "P90", "Above", "Rate"],
        6,
    )
    st.markdown("#### Order timeline")
    ticket = st.selectbox("Anonymous display key", part.Ticket.tolist(), key="ticket")
    item = part[part.Ticket == ticket].iloc[0]
    shipped = item.Ordered + pd.Timedelta(days=int(item.Gap))
    msg(f"{item.Mode}  ·  {item.Product}  ·  {item.State}  ·  {int(item.Units)} units")
    st.markdown(
        f"**Ordered**  {item.Ordered:%d %b %Y}   →   **Ship date on file**  {shipped:%d %b %Y}   ·   {int(item.Gap):,} recorded days"
    )
    if kind == "Scenario":
        st.caption(
            f"Scenario duration for this order is {int(item.Scenario)} days. The scenario does not replace either date on file."
        )
    z = part[["Ticket", "Ordered", "Mode", "Days", "Units", "Lines"]].copy()
    z["Ship date on file"] = (
        part.Ordered + pd.to_timedelta(part.Gap, unit="D")
    ).dt.date
    table(
        z[["Ticket", "Ordered", "Ship date on file", "Mode", "Days", "Units", "Lines"]],
        rows=7,
    )
with quality:
    st.subheader("What the records support")
    st.write(
        "The full case has 10,194 rows, 8,549 supplied order IDs and 5,111 candidate order prefixes. Repeated product rows share the same timing and route within each ID. Volumes count IDs, which can differ from parcels."
    )
    table(
        summarise(
            q.assign(
                Band=pd.cut(
                    q.Gap,
                    [0, 1000, 1450, 2000],
                    labels=["904–915", "1,269–1,277", "1,634–1,642"],
                ).astype(str)
            ),
            "Band",
            limit,
        ),
        ["Band", "Orders", "Lines"],
    )
    st.markdown("#### How timing works")
    st.write(
        "Recorded uses calendar days from the supplied order date to shipment. Screened keeps only 0–30 days, a diagnostic range. All supplied gaps fail. Scenario restores the year embedded in the order ID, verified against Maven, then removes 2,000 days from the reference gap. The offset is hypothetical. Arrival dates and service promises are absent."
    )
    st.write(
        "Above means strictly greater than the slider value. SD uses the sample formula. Score = 100 × max(0, 1 − mean days / 7). Seven days is a display anchor. Scores saturate at zero in the recorded view."
    )
    st.markdown("#### Factory register")
    st.write(
        "The five coordinates and fifteen mappings match the project brief and Maven reference. Six Fizzy Lifting Drinks lines say Sugar in sales and Other in the catalogue. The ID and product name both identify Sugar Shack. These are inferred origins, not dispatch scans."
    )
    table(sites)
    table(ref[["Product ID", "Product Name", "Factory", "Division"]], rows=15)
    st.markdown(
        "[Maven Analytics · US Candy Distributor](https://mavenanalytics.io/data-playground/us-candy-distributor) · [Project brief 28357](https://projects.unifiedmentor.com/project_instructions?id=28357)"
    )
    st.caption(
        "The demonstration derives from the public reference, reconciled to the assignment. Order and customer IDs are omitted. All dates in the filters refer to supplied order dates."
    )
