"""Offline, paired input audit. Save only aggregate sensitivity results."""

from routes import *
import sys


def audit(q):
    u = q[q.Country.eq("United States")].copy()
    u["Basket"] = [i.removesuffix("-" + p) for i, p in zip(u.index, u["Product ID"])]
    assert (
        u.groupby("Basket")[["State", "Mode", "Scenario", "Gap", "Region"]]
        .nunique()
        .max()
        .max()
        == 1
    )
    print(
        "Approximate basket count",
        u.Basket.nunique(),
        "multi-origin",
        u.groupby("Basket").Factory.nunique().gt(1).sum(),
    )
    u["Flag"] = u.Scenario.gt(5)
    for n, x in [
        ("lines", u.loc[u.index.repeat(u.Lines)]),
        ("ID", u),
        ("ID prefix", u.drop_duplicates("Basket")),
        ("Prefix x origin", u.drop_duplicates(["Basket", "Factory"])),
    ]:
        print(n, len(x), x.Scenario.mean(), x.Flag.mean(), x.Flag.sum())
    s = (
        u.groupby("Basket")
        .agg(n=("Flag", "size"), hits=("Flag", "sum"), days=("Scenario", "sum"))
        .to_numpy()
    )
    gen = np.random.default_rng(28357)
    sim = []
    for i in range(40):
        z = s[gen.integers(0, len(s), size=(50, len(s)))].sum(axis=1)
        sim.append(z[:, 1:] / z[:, 0:1])
    print(
        "95% cluster resampling intervals, conditional on scenario, threshold exceedance then mean"
    )
    print(np.quantile(np.vstack(sim), [0.025, 0.975], axis=0))
    print("Division validation")
    print(
        (u.Division != u["Product ID"].map(ref.set_index("Product ID").Division)).sum(),
        "division disagreements",
    )
    print(pd.crosstab(u.Ordered.dt.year, u.Reference.dt.year))
    print(u.groupby("Region").Mode.apply(lambda m: (m == "Standard Class").mean()))
    print("No IDs, order data or contact details are printed.")


if __name__ == "__main__":
    audit(build(*sys.argv[1:]))
