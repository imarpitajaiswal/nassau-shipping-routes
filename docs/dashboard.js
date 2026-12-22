"use strict";
const $ = (id) => document.getElementById(id),
  enc = (v) =>
    String(v)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
const fields = Object.keys(DATA.keys),
  source = DATA.rows.map((r, i) =>
    Object.assign(
      {
        gap: r[7],
        scenario: r[8],
        qty: r[9],
        cost: r[10],
        lines: r[11],
        ticket: "R" + String(i + 1).padStart(5, "0"),
      },
      Object.fromEntries(fields.map((k, j) => [k, DATA.keys[k][r[j]]])),
    ),
  );
const defaults = {
  Country: "United States",
  State: "",
  Region: "",
  Product: "",
  Factory: "",
  Mode: "",
  start: "2024-01-02",
  end: "2025-12-31",
  floor: 30,
  limit: 5,
};
let f = { ...defaults },
  mode = "scenario",
  tab = "overview",
  dest = "State",
  order = "fast",
  metric = "N",
  list = [],
  routes = [],
  base = {};
const num = (n) => Number(n).toLocaleString("en-US"),
  pct = (x) => (x == null ? "—" : x.toFixed(1) + "%"),
  fixed = (n, k = 2) => (n == null ? "—" : n.toFixed(k)),
  sum = (a, key) => a.reduce((s, o) => s + o[key], 0);
function quant(a, t) {
  const j = (a.length - 1) * t,
    k = Math.floor(j);
  return a[k] + (j - k) * ((a[k + 1] ?? a[k]) - a[k]);
}
function summary(a, key = "All") {
  const N = a.length,
    v = a
      .map((o) => o.d)
      .filter(Number.isFinite)
      .sort((a, b) => a - b),
    n = v.length,
    mean = n ? v.reduce((x, y) => x + y, 0) / n : null,
    above = n ? v.filter((x) => x > f.limit).length : null;
  return {
    key,
    N,
    n,
    mean,
    above,
    rate: n ? (100 * above) / n : null,
    sd:
      n > 1
        ? Math.sqrt(v.reduce((s, x) => s + (x - mean) ** 2, 0) / (n - 1))
        : null,
    p90: n ? quant(v, 0.9) : null,
    score: n ? 100 * Math.max(0, 1 - mean / 7) : null,
    cost: sum(a, "cost") / sum(a, "qty"),
    a,
  };
}
function group(a, key) {
  let g = new Map();
  for (let o of a) {
    let k = typeof key == "string" ? o[key] : key(o);
    if (!g.has(k)) g.set(k, []);
    g.get(k).push(o);
  }
  return [...g]
    .map(([key, v]) => summary(v, key))
    .sort((a, b) => b.N - a.N || a.key.localeCompare(b.key));
}
function opt(v, n, sel) {
  return (
    '<option value="' +
    enc(v) +
    '" ' +
    (v == sel ? "selected" : "") +
    ">" +
    enc(n) +
    "</option>"
  );
}
function picker(id, opts, sel, label) {
  return (
    '<select id="' +
    id +
    '" aria-label="' +
    label +
    '">' +
    Object.entries(opts)
      .map(([v, n]) => opt(v, n, sel))
      .join("") +
    "</select>"
  );
}
function filterForm() {
  const form = $("fields");
  const build = (k) =>
    "<label>" +
    ({ State: "State or province", Mode: "Ship mode" }[k] || k) +
    '<select id="filter' +
    k +
    '">' +
    (k == "Country" ? "" : opt("", "All", f[k])) +
    DATA.keys[k].map((v) => opt(v, v, f[k])).join("") +
    "</select></label>";
  const date = (k) =>
    "<label>" +
    (k == "start" ? "Order date from" : "Through") +
    '<input type="date" required id="' +
    k +
    '" min="' +
    defaults.start +
    '" max="' +
    defaults.end +
    '" value="' +
    f[k] +
    '"></label>';
  const slide = (k, l, min, max) =>
    "<label><span>" +
    l +
    ' <b id="value' +
    k +
    '">' +
    f[k] +
    '</b></span><input type="range" id="' +
    k +
    '" min="' +
    min +
    '" max="' +
    max +
    '" value="' +
    f[k] +
    '"></label>';
  form.innerHTML =
    build("Country") +
    '<div class="row">' +
    date("start") +
    date("end") +
    "</div>" +
    ["Region", "State", "Factory", "Product", "Mode"].map(build).join("") +
    slide("limit", "Flag above (days)", 0, mode == "recorded" ? 1650 : 30) +
    slide("floor", "Minimum orders to rank", 1, 150) +
    '<span role="alert" id="error"></span>';
  for (let k of ["limit", "floor"])
    $(k).oninput = () => ($("value" + k).textContent = $(k).value);
  function states() {
    let active = $("filterCountry").value,
      reg = $("filterRegion").value,
      st = $("filterState"),
      prev = st.value;
    st.innerHTML =
      opt("", "All", "") +
      [
        ...new Set(
          source
            .filter((o) => o.Country == active && (!reg || reg == o.Region))
            .map((o) => o.State),
        ),
      ]
        .sort()
        .map((v) => opt(v, v, prev))
        .join("");
  }
  $("filterCountry").onchange = () => {
    $("filterRegion").value = "";
    states();
  };
  $("filterRegion").onchange = states;
  states();
}
$("filters").onclick = () => {
  filterForm();
  $("drawer").showModal();
};
$("apply").onclick = (e) => {
  if ($("start").value > $("end").value) {
    e.preventDefault();
    $("error").textContent = "Choose an end date on or after the start.";
    return;
  }
  if (!$("start").value || !$("end").value) return;
  for (let k of fields.slice(0, 6)) f[k] = $("filter" + k).value;
  for (let k of ["start", "end", "limit", "floor"])
    f[k] = ["start", "end"].includes(k) ? $(k).value : Number($(k).value);
  render();
};
function reset() {
  f = { ...defaults };
  $("basis").value = mode = "scenario";
  order = "fast";
  metric = "N";
  dest = "State";
  $("drawer").close();
  render();
}
$("reset").onclick = reset;
$("basis").onchange = (e) => {
  mode = e.target.value;
  f.limit = mode == "recorded" ? 1274 : 5;
  metric = "N";
  render();
};
$("nav").onclick = (e) => {
  if (e.target.dataset.tab) {
    tab = e.target.dataset.tab;
    render();
  }
};
const stat = (h, v, d) =>
  '<div class="stat"><span>' +
  h +
  "</span><b>" +
  v +
  "</b><small>" +
  d +
  "</small></div>";
function bars(g, k, orange = false) {
  let max = Math.max(1, ...g.map((t) => t[k]));
  return g
    .map(
      (t) =>
        '<div class="bar"><div>' +
        enc(t.key) +
        '</div><div class="rail"><i style="width:' +
        (100 * t[k]) / max +
        "%;" +
        (orange ? "background:#c65e35" : "") +
        '"></i></div><span>' +
        (k == "N" ? num(t.N) : fixed(t[k])) +
        "</span></div>",
    )
    .join("");
}
function table(head, rows) {
  return (
    '<div class="scroll"><table><thead><tr>' +
    head.map((x) => "<th>" + x + "</th>").join("") +
    "</tr></thead><tbody>" +
    rows
      .map(
        (r) => "<tr>" + r.map((v) => "<td>" + v + "</td>").join("") + "</tr>",
      )
      .join("") +
    "</tbody></table></div>"
  );
}
function comparison(g, title, links = false, cost = false) {
  if (!g.length)
    return '<div class="empty">No eligible groups. Try all routes, a lower minimum or another timing view.</div>';
  return table(
    [
      title,
      "Order IDs",
      "Mean days",
      "SD",
      "P90",
      "Above " + f.limit + " d",
      "Share",
      cost ? "Mfg. / unit" : "Score",
    ],
    g.map((t) => [
      links
        ? '<button class="link" data-route="' +
          routes.indexOf(t) +
          '">' +
          enc(t.key) +
          "</button>"
        : enc(t.key),
      num(t.N),
      fixed(t.mean),
      fixed(t.sd),
      fixed(t.p90, 1),
      t.n ? num(t.above) : "—",
      pct(t.rate),
      cost ? fixed(t.cost) : fixed(t.score, 1),
    ]),
  );
}
function leaderboard() {
  const eligible = routes
      .filter((t) => t.n >= f.floor)
      .sort(
        (a, b) => a.mean - b.mean || b.N - a.N || a.key.localeCompare(b.key),
      ),
    view =
      order == "all"
        ? routes
        : order == "fast"
          ? eligible.slice(0, 10)
          : eligible.slice(-10).reverse();
  return (
    '<article><div class="spread"><h2>Route leaderboard</h2><div class="key">' +
    picker(
      "level",
      { State: "By state / province", Region: "By region" },
      dest,
      "Route grouping",
    ) +
    picker(
      "rank",
      { fast: "Fastest 10", slow: "Slowest 10", all: "All by volume" },
      order,
      "Rank by",
    ) +
    '</div></div><p class="desc">' +
    eligible.length +
    " of " +
    routes.length +
    " routes have at least " +
    f.floor +
    " timed IDs. Select a route for order details.</p>" +
    comparison(view, "Factory / destination", true) +
    "</article>"
  );
}
function mapblock(s) {
  if (f.Country == "Canada")
    return (
      '<article><h2>Canadian provinces</h2><p class="desc">Order IDs by destination</p>' +
      bars(s, "N") +
      "</article>"
    );
  let label = {
    N: "Order volume",
    mean: "Mean days",
    rate: "Above threshold %",
    above: "Flagged IDs",
  };
  if (!base.n) {
    metric = "N";
    label = { N: "Order volume" };
  }
  let by = new Map(s.map((d) => [d.key, d])),
    all = s.map((d) => d[metric]),
    low = Math.min(...all),
    high = Math.max(...all);
  const palette =
    metric == "N"
      ? ["#dcefeb", "#b0ded3", "#79c7bb", "#38a69b", "#118277", "#02554f"]
      : ["#d6eeeb", "#a4dace", "#efdaaa", "#f4b778", "#da7851", "#ae4220"];
  const fmt = (n) =>
    metric == "rate" ? pct(n) : metric == "mean" ? fixed(n) : num(n);
  const shapes = Object.entries(DATA.map)
    .map(([k, p]) => {
      let a = by.get(k),
        color = a
          ? palette[
              high == low
                ? 3
                : Math.round((5 * (a[metric] - low)) / (high - low))
            ]
          : "#e5e9ed";
      const info =
        k +
        (a
          ? " · " +
            num(a.N) +
            " IDs · " +
            fixed(a.mean) +
            " days · " +
            pct(a.rate) +
            " above"
          : " · No matches");
      return (
        '<path d="' +
        p +
        '" fill="' +
        color +
        '" fill-rule="evenodd" ' +
        (a ? 'tabindex="0" role="button" data-state="' + enc(k) + '" ' : "") +
        'aria-label="' +
        enc(info) +
        '"><title>' +
        enc(info) +
        "</title></path>"
      );
    })
    .join("");
  let pins = Object.entries(DATA.pins)
    .filter(([k]) => list.some((o) => o.Factory == k))
    .map(
      ([k, [x, y]]) =>
        '<circle cx="' +
        x +
        '" cy="' +
        y +
        '" r="6.5"><title>' +
        enc(k) +
        "</title></circle>",
    )
    .join("");
  return (
    '<article><div class="spread"><h2>US destinations</h2>' +
    picker("shade", label, metric, "Map metric") +
    '</div><div class="desc" id="hover">Select a state to filter all views.</div><svg class="geo" viewBox="0 0 800 ' +
    DATA.height +
    '" aria-label="Contiguous United States and District of Columbia">' +
    shapes +
    pins +
    '</svg><div class="legend">' +
    fmt(low) +
    '<i class="ramp" style="background:linear-gradient(90deg,' +
    palette.join(",") +
    ')"></i>' +
    fmt(high) +
    '<i class="dot"></i>Factory</div></article>'
  );
}
function overview() {
  let state = group(list, "State"),
    threshold = quant(
      state.map((t) => t.N).sort((a, b) => a - b),
      0.75,
    ),
    watch = state
      .filter((t) => t.N >= threshold && t.mean > base.mean)
      .sort((a, b) => b.above - a.above);
  return (
    '<div class="grid">' +
    mapblock(state) +
    '<article><h2>Factory volume</h2><p class="desc">Distinct order IDs by assigned origin</p>' +
    bars(group(list, "Factory"), "N") +
    '<div class="sep"></div><h2>Destination regions</h2><p class="desc">' +
    (base.n ? "Mean interval in days" : "Order IDs") +
    "</p>" +
    bars(group(list, "Region"), base.n ? "mean" : "N", true) +
    "</article></div>" +
    leaderboard() +
    '<article><h2>Destinations to review</h2><p class="desc">At least ' +
    Math.ceil(threshold) +
    " orders and a mean above the filtered average. This screen does not establish congestion.</p>" +
    comparison(watch, "Destination") +
    "</article>"
  );
}
function modes() {
  let grouped = group(list, (o) =>
    o.Mode == "Standard Class" ? "Standard" : "Expedited",
  );
  return (
    '<article><h2>Shipping methods</h2><p class="desc">Expedited includes First Class, Second Class and Same Day. Product cost per unit excludes freight.</p>' +
    comparison(group(list, "Mode"), "Mode", false, true) +
    comparison(grouped, "Service", false, true) +
    "</article><article><h2>Routes by service</h2>" +
    comparison(
      group(list, (o) => o.Factory + " / " + o[dest] + " / " + o.Mode),
      "Route and mode",
    ) +
    "</article>"
  );
}
function audit() {
  return (
    '<article class="audit"><h2>Why the dates need review</h2><p>All 10,194 lines show gaps of 904–1,642 days. The 8,549 product-specific order IDs comprise 8,389 US and 160 Canadian IDs. IDs are proxies for shipments. No customer arrival date or service guarantee is present.</p><h2>Which numbers can I trust?</h2><p>Use counts for planning an audit. Recorded dates use literal order-to-ship gaps. The 0–30 day screen leaves timing blank. The scenario restores the order year encoded in the ID and verified against Maven, then subtracts an assumed 2,000 days. Only the year restoration has reference support.</p><p>Flags are strictly above the selected threshold. SD uses the sample denominator. P90 uses linear interpolation. Score equals 100 × max(0, 1 − mean days / 7). Seven days is an illustrative anchor. Unavailable metrics display a dash.</p><h2>Assigned factory origins</h2><p>All five factory locations and 15 product assignments match the case references. Six Fizzy Lifting Drinks lines have a division conflict. Their ID and name agree on Sugar Shack. Public display keys omit the original order and customer identifiers.</p>' +
    table(
      ["Product", "Assigned origin"],
      DATA.keys.Product.map((k) => [
        enc(k),
        enc(source.find((o) => o.Product == k).Factory),
      ]),
    ) +
    "</article>"
  );
}
function detail(t) {
  let date = (o) =>
    new Date(Date.parse(o.Ordered) + o.gap * 86400000)
      .toISOString()
      .slice(0, 10);
  $("trail").innerHTML =
    "<h2>" +
    enc(t.key) +
    '</h2><p class="desc">' +
    num(t.N) +
    " order IDs · " +
    mode +
    " timing · " +
    fixed(t.mean) +
    " mean days</p>" +
    comparison(group(t.a, "State"), "Destination") +
    '<h2 style="margin-top:20px">Order timeline</h2><p class="desc">The two dates are the supplied endpoints. The last column uses the selected timing view.</p>' +
    table(
      ["Key", "Order date", "Ship date", "Service", "Product", "Units", "Days"],
      t.a
        .slice()
        .sort((a, b) => a.Ordered.localeCompare(b.Ordered))
        .map((o) => [
          o.ticket,
          o.Ordered,
          date(o),
          o.Mode,
          o.Product,
          o.qty,
          o.d ?? "—",
        ]),
    );
  $("details").showModal();
}
function render() {
  const isRec = mode == "recorded",
    scenario = mode == "scenario";
  $("condition").innerHTML = scenario
    ? "<b>Scenario only.</b> All recorded gaps are 904–1,642 days. This view uses reference order years and an unverified 2,000-day offset."
    : isRec
      ? "<b>Recorded dates.</b> These unusually long calendar gaps cannot establish actual dispatch performance."
      : "<b>Screened dates.</b> No order passes the 0–30 day check. Counts remain visible and missing times display a dash.";
  const active = Object.keys(f).filter((k) => f[k] !== defaults[k]);
  $("count").textContent = active.length || "";
  $("selection").innerHTML =
    "<strong>" +
    f.Country +
    "</strong> · " +
    f.start +
    " to " +
    f.end +
    " · Above " +
    f.limit +
    " days" +
    active
      .filter((k) =>
        ["Region", "State", "Product", "Factory", "Mode"].includes(k),
      )
      .map((k) => '<button data-clear="' + k + '">' + enc(f[k]) + " ×</button>")
      .join("") +
    (active.length ? '<button id="clear">Reset filters</button>' : "");
  const chosen = fields.slice(0, 6).filter((k) => f[k]);
  list = source.filter(
    (o) =>
      o.Ordered >= f.start &&
      o.Ordered <= f.end &&
      chosen.every((k) => o[k] == f[k]),
  );
  list.forEach(
    (o) => (o.d = scenario ? o.scenario : isRec || o.gap <= 30 ? o.gap : null),
  );
  base = summary(list);
  routes = group(list, (o) => o.Factory + " / " + o[dest]);
  document
    .querySelectorAll("[data-tab]")
    .forEach((b) => b.classList.toggle("active", b.dataset.tab == tab));
  $("export").disabled = !list.length;
  $("kpis").innerHTML =
    stat(
      "Order IDs",
      num(list.length),
      num(sum(list, "lines")) + " product lines",
    ) +
    stat("Routes", num(routes.length), "Factory to " + dest.toLowerCase()) +
    stat(
      "Mean gap",
      fixed(base.mean) + (base.n ? " d" : ""),
      num(base.n) + " timed IDs",
    ) +
    stat(
      "Above " + f.limit + " days",
      pct(base.rate),
      base.n ? num(base.above) + " flagged IDs" : "No eligible intervals",
    );
  $("main").innerHTML =
    tab == "audit"
      ? audit()
      : !list.length
        ? '<article class="empty">No matches. Reset filters to restore the full view.</article>'
        : tab == "overview"
          ? overview()
          : tab == "modes"
            ? modes()
            : leaderboard() +
              "<article><h2>All destinations</h2>" +
              comparison(group(list, "State"), "Destination") +
              "</article>";
  if ($("level"))
    $("level").onchange = (e) => {
      dest = e.target.value;
      render();
    };
  if ($("rank"))
    $("rank").onchange = (e) => {
      order = e.target.value;
      render();
    };
  if ($("shade"))
    $("shade").onchange = (e) => {
      metric = e.target.value;
      render();
    };
  if ($("clear")) $("clear").onclick = reset;
  document.querySelectorAll("[data-state]").forEach((p) => {
    p.onmouseenter = p.onfocus = () => {
      $("hover").textContent = p.getAttribute("aria-label");
    };
    p.onmouseleave = p.onblur = () => {
      $("hover").textContent = "Select a state to filter all views.";
    };
    p.onclick = () => {
      f.State = p.dataset.state;
      render();
    };
    p.onkeydown = (e) => {
      if (e.key == "Enter" || e.key == " ") {
        e.preventDefault();
        p.onclick();
      }
    };
  });
  document
    .querySelectorAll("[data-route]")
    .forEach((p) => (p.onclick = () => detail(routes[+p.dataset.route])));
  document.querySelectorAll("[data-clear]").forEach(
    (b) =>
      (b.onclick = () => {
        f[b.dataset.clear] = "";
        render();
      }),
  );
}
$("export").onclick = () => {
  let a = [
      [
        "Timing",
        "Threshold",
        "Grouping",
        "Route",
        "IDs",
        "Mean days",
        "SD",
        "P90",
        "Above",
        "Percent",
        "Score",
      ],
      ...routes.map((t) => [
        mode,
        f.limit,
        dest,
        t.key,
        t.N,
        t.mean,
        t.sd,
        t.p90,
        t.above,
        t.rate,
        t.score,
      ]),
    ],
    blob = new Blob(
      [
        a
          .map((r) =>
            r
              .map((v) => '"' + String(v ?? "").replaceAll('"', '""') + '"')
              .join(","),
          )
          .join("\r\n"),
      ],
      { type: "text/csv;charset=utf-8" },
    );
  let link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "nassau-" + mode + ".csv";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 5000);
};
render();
