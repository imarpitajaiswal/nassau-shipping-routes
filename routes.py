"""Nassau case study. All periods in elapsed calendar days."""

from pathlib import Path
from hashlib import sha256
import pandas as pd
import numpy as np
import zipfile

ROOT = Path(__file__).resolve().parent
ref = pd.read_csv(ROOT / "data/products.csv")
sites = pd.read_csv(ROOT / "data/factories.csv")
EXPECTED = "6ae9208e77ce410e90073b19813d29f89853ce9f3cce43d41f9643781696e94f"
PUBLIC = "ea088fc31cbbd628cda03432c30bd35c48f4bf6d09b4276fd7a312b65aa5a7d4"
URL = "https://maven-datasets.s3.amazonaws.com/US+Candy+Distributor/US+Candy+Distributor.zip"
KEY = [
    "Order ID",
    "Order Date",
    "Ship Date",
    "Ship Mode",
    "Country/Region",
    "State/Province",
    "Region",
    "Product ID",
    "Product Name",
    "Division",
]
MODES = ["Same Day", "First Class", "Second Class", "Standard Class"]


def check_refs():
    if (
        ref["Product ID"].duplicated().any()
        or ref["Product Name"].duplicated().any()
        or sites.Factory.duplicated().any()
        or set(sites.Factory) != set(ref.Factory)
        or ref.isna().any().any()
        or sites.isna().any().any()
        or not (
            sites.Latitude.between(-90, 90) & sites.Longitude.between(-180, 180)
        ).all()
    ):
        raise ValueError("Invalid factory or product reference.")


def validate(d):
    """Return one record per supplied order ID. Reject all lines of a broken ID."""
    check_refs()
    columns = ["Row ID"] + KEY + ["Sales", "Units", "Gross Profit", "Cost"]
    missing = set(columns) - set(d)
    if missing:
        raise ValueError("Missing fields: " + ", ".join(sorted(missing)))
    x = d[columns].copy()
    for k in ["Row ID"] + KEY:
        x[k] = x[k].astype("string").str.strip().replace("", pd.NA)
    for k in ["Country/Region", "State/Province", "Region", "Ship Mode"]:
        x[k] = x[k].str.replace(r"\s+", " ", regex=True)
    for k in ["Order Date", "Ship Date"]:
        x[k] = pd.to_datetime(x[k], format="%d-%m-%Y", errors="coerce")
    for k in ["Units", "Sales", "Gross Profit", "Cost"]:
        x[k] = pd.to_numeric(x[k], errors="coerce")
    x = x.merge(
        ref[["Product ID", "Product Name", "Factory"]],
        how="left",
        on=["Product ID", "Product Name"],
        validate="many_to_one",
    )
    invalid = (
        x.isna().any(axis=1)
        | x["Row ID"].duplicated(keep=False)
        | ~x["Ship Mode"].isin(MODES)
        | ~x["Country/Region"].isin(["United States", "Canada"])
    )
    invalid |= x["Ship Date"].lt(x["Order Date"]) | ~np.isfinite(
        x[["Sales", "Cost", "Gross Profit", "Units"]].to_numpy(dtype=float)
    ).all(axis=1)
    invalid |= (
        (x.Sales <= 0)
        | (x.Cost < 0)
        | (x.Units <= 0)
        | (x.Units % 1 != 0)
        | ((x.Sales - x.Cost - x["Gross Profit"]).abs() > 0.010001)
    )
    invalid |= x["Order ID"].isin(
        x.groupby("Order ID")[KEY[1:]]
        .nunique()
        .gt(1)
        .any(axis=1)
        .loc[lambda s: s]
        .index
    )
    x = x.loc[~invalid & ~x["Order ID"].isin(x.loc[invalid, "Order ID"])].copy()
    if x.empty:
        raise ValueError("No complete and consistent orders to score.")
    group = x.groupby("Order ID", sort=True)
    r = (
        group[KEY[1:] + ["Factory"]]
        .first()
        .join(group[["Units", "Sales", "Cost", "Gross Profit"]].sum())
    )
    r["Lines"] = group.size()
    r["Gap"] = (r["Ship Date"] - r["Order Date"]).dt.days
    return r.rename(
        columns={
            "State/Province": "State",
            "Country/Region": "Country",
            "Product Name": "Product",
            "Ship Mode": "Mode",
            "Order Date": "Ordered",
            "Ship Date": "Shipped",
        }
    ), len(d) - len(x)


def build(a, m):
    """Verify the supplied case against a pinned public reference before modelling an offset."""
    if (
        sha256(Path(a).read_bytes()).hexdigest() != EXPECTED
        or sha256(Path(m).read_bytes()).hexdigest() != PUBLIC
    ):
        raise ValueError(
            "The offset study only applies to the checked dataset revisions."
        )
    src = pd.read_csv(a, dtype=str)
    with zipfile.ZipFile(m) as z:
        pub = pd.read_csv(z.open("Candy_Sales.csv"), dtype=str)
        for df, name in [(ref, "Candy_Products.csv"), (sites, "Candy_Factories.csv")]:
            pd.testing.assert_frame_equal(df, pd.read_csv(z.open(name)))
    s = src.set_index("Row ID").sort_index()
    p = pub.set_index("Row ID").sort_index()
    pd.testing.assert_frame_equal(
        s.drop(columns=["Order Date", "Ship Date", "Postal Code"]),
        p.drop(columns=["Order Date", "Ship Date", "Postal Code"]),
    )
    assert (s["Postal Code"].str.zfill(5) == p["Postal Code"].str.zfill(5)).all()
    assert (
        pd.to_datetime(s["Ship Date"], format="%d-%m-%Y")
        == pd.to_datetime(p["Ship Date"])
    ).all()
    assert (
        pd.to_datetime(
            s["Order Date"].str[:6] + s["Order ID"].str[3:7], format="%d-%m-%Y"
        )
        == pd.to_datetime(p["Order Date"])
    ).all()
    # Derive the public demonstrator solely from the public-domain reference.
    pub["Order Date"] = pd.to_datetime(pub["Order Date"]).dt.strftime("%d-%m-") + pub[
        "Order Date"
    ].str[:4].map({"2021": "2024", "2022": "2024", "2023": "2025", "2024": "2025"})
    pub["Ship Date"] = pd.to_datetime(pub["Ship Date"]).dt.strftime("%d-%m-%Y")
    r, lost = validate(src)
    q, bad = validate(pub)
    pd.testing.assert_frame_equal(q, r, check_exact=False, atol=1e-8)
    assert lost == bad == 0 and len(q) == 8549
    q["Reference"] = pd.to_datetime(
        q.Ordered.dt.strftime("%d-%m-") + q.index.str[3:7], format="%d-%m-%Y"
    )
    q["Scenario"] = (q.Shipped - q.Reference).dt.days - 2000
    assert q.Scenario.between(0, 11).all()
    return q


def publish(q):
    # Opaque display keys and no row/order/customer IDs, addresses, revenues or profit.
    keep = [
        "Country",
        "Region",
        "State",
        "Mode",
        "Product ID",
        "Ordered",
        "Gap",
        "Scenario",
        "Units",
        "Cost",
        "Lines",
    ]
    a = q[keep].sample(frac=1, random_state=28357).reset_index(drop=True)
    a.to_csv(
        ROOT / "data/case.csv.gz",
        index=False,
        float_format="%.2f",
        compression={"method": "gzip", "mtime": 0},
    )


def read_case():
    x = pd.read_csv(ROOT / "data/case.csv.gz", parse_dates=["Ordered"])
    x = x.merge(
        ref[["Product ID", "Factory", "Product Name", "Division"]],
        on="Product ID",
        validate="many_to_one",
        how="left",
    ).rename(columns={"Product Name": "Product"})
    if (
        x.Factory.isna().any()
        or x.isna().any().any()
        or not x.Scenario.between(0, 11).all()
    ):
        raise ValueError("Invalid demonstration file.")
    x["Ticket"] = ["R%05d" % k for k in range(1, len(x) + 1)]
    return x


def basis(x, kind):
    y = x.copy()
    if kind == "Scenario":
        y["Days"] = y.Scenario
    elif kind == "Screened":
        y["Days"] = y.Gap.where(y.Gap.between(0, 30))
    elif kind == "Recorded":
        y["Days"] = y.Gap
    else:
        raise ValueError("Unknown time basis")
    return y


def summarise(x, keys, threshold=5):
    if isinstance(keys, str):
        keys = [keys]
    y = x.assign(Exceeds=x.Days.gt(threshold).where(x.Days.notna()).astype(float))
    g = y.groupby(keys, observed=True)
    a = g.agg(
        Orders=("Days", "size"),
        Timed=("Days", "count"),
        Mean=("Days", "mean"),
        Median=("Days", "median"),
        SD=("Days", "std"),
        P90=("Days", lambda s: s.quantile(0.9) if s.notna().any() else np.nan),
        Above=("Exceeds", "sum"),
        Rate=("Exceeds", "mean"),
        Units=("Units", "sum"),
        Cost=("Cost", "sum"),
        Lines=("Lines", "sum"),
    )
    a["Above"] = a.Above.where(a.Timed > 0)
    a["Rate"] *= 100
    a["Cost / unit"] = a.Cost / a.Units.where(a.Units > 0)
    a["Score"] = (100 * (1 - a.Mean / 7)).clip(0, 100)
    return (
        a.reset_index()
        .sort_values(["Orders"] + keys, ascending=[False] + [True] * len(keys))
        .reset_index(drop=True)
    )


def rankings(a, minimum=30):
    dest = "State" if "State" in a else "Region"
    q = a[a.Timed >= minimum].sort_values(
        ["Mean", "Orders", "Factory", dest], ascending=[True, False, True, True]
    )
    return q.head(10), q.iloc[::-1].head(10)
