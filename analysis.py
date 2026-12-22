"""Recreate the paper's aggregate tables from only the published demonstrator."""

from routes import *


def study(dst):
    dst = Path(dst)
    dst.mkdir(exist_ok=True, parents=True)
    d = read_case()
    u = basis(d.query("Country=='United States'"), "Scenario")

    def save(a, f):
        a.to_csv(dst / (f + ".csv"), index=False, float_format="%.7f")

    for k, v in {
        "us": u,
        "canada": basis(d.query("Country=='Canada'"), "Scenario"),
        "both": basis(d, "Scenario"),
    }.items():
        print(
            k,
            len(v),
            v.Lines.sum(),
            v.Gap.mean(),
            v.Days.mean(),
            v.Days.std(),
            v.Days.median(),
            v.Days.quantile(0.9),
            v.Days.gt(5).sum(),
            (v.Days * v.Lines).sum() / v.Lines.sum(),
            v.Units.sum(),
            v.Cost.sum(),
        )
        if k == "canada":
            save(summarise(v, "State"), "canada")
    for key in [
        "Factory",
        "Mode",
        "Region",
        "State",
        "Product",
        ["Factory", "Region"],
        ["Region", "Mode"],
    ]:
        save(summarise(u, key), key if isinstance(key, str) else "_".join(key))
    a = summarise(u, ["Factory", "State"])
    # Compare route vs the expected mean from its service shares at national mode means.
    u["Expected"] = u.groupby("Mode").Days.transform("mean")
    u["Residual"] = u.Days - u.Expected
    u["Std"] = u.Mode.eq("Standard Class")
    u["Half"] = u.Ordered.dt.year
    k = ["Factory", "State"]
    groups = u.groupby(k)
    grouped = groups.agg(
        Expected=("Expected", "mean"),
        MixGap=("Residual", "mean"),
        StandardShare=("Std", "mean"),
        Raw=("Gap", "mean"),
    ).reset_index()
    a = a.merge(grouped, on=k)
    save(a, "routes")
    fs = rankings(a)
    for lbl, val in zip(["fastest", "slowest"], fs):
        save(val, lbl)
    e = a.query("Orders>=30").copy()
    for s in ["Raw", "Mean", "MixGap"]:
        e["rank" + s] = e[s].rank()
    e = e.sort_values("Mean")
    print(
        "corr and overlap",
        e[["rankMean", "rankRaw", "rankMixGap"]].corr(),
        len(e),
        e.Orders.sum(),
    )
    for v in ["Raw", "MixGap"]:
        for pos in [True, False]:
            base = e.sort_values("Mean", ascending=pos).head(10).index
            alt = e.sort_values(v, ascending=pos).head(10).index
            print(v, pos, len(base.intersection(alt)))
    save(e, "eligible")
    states = summarise(u, "State")
    floor = states.Orders.quantile(0.75)
    screen = states[
        (states.Mean > u.Days.mean()) & (states.Orders >= floor)
    ].sort_values("Above", ascending=False)
    print(
        "floor",
        floor,
        screen[["State", "Orders", "Mean", "Above"]].to_string(index=False),
    )
    save(screen, "review")
    save(
        summarise(
            u.assign(Service=np.where(u.Std, "Standard", "Expedited")), "Service"
        ),
        "service",
    )
    cuts = []
    for t in [0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11]:
        total = u.Days.gt(t).sum()
        cuts.append(
            [t, total, 100 * total / len(u)]
            + [len(u[(u.Mode == m) & (u.Days > t)]) for m in MODES]
        )
    save(
        pd.DataFrame(cuts, columns=["Days", "Above", "Percent"] + MODES), "sensitivity"
    )
    save(pd.crosstab(u.Mode, u.Days).reset_index(), "distribution")
    save(
        summarise(u.assign(Month=u.Ordered.dt.strftime("%Y-%m")), "Month").sort_values(
            "Month"
        ),
        "months",
    )
    save(summarise(u.assign(Year=u.Ordered.dt.year), "Year"), "years")
    save(
        summarise(
            u.assign(
                Band=pd.cut(
                    u.Gap,
                    [0, 1000, 1450, 2000],
                    labels=["904-915", "1269-1277", "1634-1642"],
                ).astype(str)
            ),
            "Band",
        ),
        "bands",
    )
    print(
        "threshold totals",
        [
            (i, (a.Orders >= i).sum(), a.Orders[a.Orders >= i].sum())
            for i in [1, 10, 20, 30, 50, 100, 200]
        ],
    )
    print("flags top 3", states.head(3).Above.sum(), states.head(3).Orders.sum())
    # Repeated order prefixes are not available publicly. Sensitivity only, no inference.
    win = u.groupby(k + ["Half"]).Days.agg(["size", "mean"]).unstack()
    for m in [10, 15, 30]:
        w = win[win["size"].min(axis=1) >= m]["mean"]
        print("year stability", m, len(w), w.rank().corr().iloc[0, 1])
    save(win["mean"].join(win["size"], rsuffix="_N").reset_index(), "year_split")


if __name__ == "__main__":
    import sys

    study(sys.argv[1] if len(sys.argv) > 1 else "results")
