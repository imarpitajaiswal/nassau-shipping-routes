# Nassau Candy Distributor | Shipping route efficiency

[Live web dashboard](https://imarpitajaiswal.github.io/nassau-shipping-routes/) · [Research paper](docs/research-paper.pdf) · [Government brief](docs/government-brief.pdf)

A Streamlit case study of **factory-to-customer dispatch intervals** for Unified Mentor project 28357. Compare destinations, investigate service mix and inspect individual order timelines. The data ends at shipment. It cannot measure the time a customer waited for delivery.

## Three ways to read the dates

Every supplied order-to-ship gap lies between 904 and 1,642 days. The dates parse correctly. They do not support ordinary dispatch timing.

| View | Interpretation |
| --- | --- |
| Scenario, default | Restore the order year from the ID, matched to Maven's reference, then subtract 2,000 days from the resulting gap. The constant is an assumption based on the minimum, not an authenticated correction. |
| Recorded | Show literal calendar-day gaps. Use this view to inspect the anomaly. |
| Screened | Keep volumes and suppress timing outside 0–30 days. No row passes. A dash means unavailable. |

The default is an exploratory scenario. Do not use these results for carrier penalties, contractual claims, delivery forecasts or routing changes.

## Run locally

Use Python 3.12. No credentials, original CSV, internet connection at run time or mapping API are required.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest test_routes test_app
python -m streamlit run app.py
```

On Windows activate the environment with `.venv\Scripts\activate`. On Streamlit Community Cloud choose the repository, branch `main`, entry point `app.py` and Python 3.12 in advanced settings.

## Web edition

The hosted dashboard uses client-side JavaScript. Open `docs/index.html` directly to use the same interactive edition offline. Its document links stay on the same host and work offline. The Streamlit app adds a monthly breakdown and extra drill-down controls. Both editions read the same set of anonymous examples.

Run `python build_web.py` to regenerate the site data from the public case, followed by `node tests/test.cjs` for an optional check of the metrics, scenarios, route details and empty states. These checks exercise the rendering functions with a minimal DOM stub. They do not test browser layout.

## Publish to GitHub Pages

Under **Settings → Pages**, select **Deploy from a branch**, choose **main** and **/docs**, then save. The website and both PDFs are served from the same directory. Publishing the whole repository as the site root is unnecessary. The Streamlit application stays at the repository root for separate deployment.

## Check the default view

- The US view includes 9,994 lines and 8,389 distinct product-specific order IDs across 177 factory–state routes. The Canadian view reports 160 IDs separately. One ID need not represent one physical shipment.
- With a floor of 30 IDs, 54 US routes qualify for the leaderboards. Change the destination to Region to regroup. CSV export retains every filtered route and records the timing basis.
- In Scenario mode, 1,524 US IDs exceed five days. Move the threshold to four and the count increases to 3,336. All five-day exceedances are Standard Class. These are review flags, not service violations.
- In Geography compare mean time with total flags. California has the greatest workload even though its mean is below the US average. Choose a factory, product or state to narrow the view.
- Route detail uses anonymous display keys. It shows recorded endpoints separately from the scenario duration. Manufacturing cost per unit is not a shipping charge.

## Methods and replication

`routes.py` validates fields, monetary reconciliation and calendars, rejects broken IDs as a whole, and combines line items with consistent attributes. The 15 product ID/name pairs determine the factory. Six Fizzy Lifting Drinks rows disagree with the catalogue on division, but their product ID and name agree. The catalogue classification is used for display.

Sample SD uses n−1, P90 uses linear interpolation, rate is the share of timed IDs strictly above the slider, and score is 100 × max(0, 1 − mean days / 7). Seven is an illustrative anchor. Means are computed over order IDs. Precision shown in tables does not drive ranking. Small groups remain visible outside ranked lists. The geography screen uses the upper quartile of destination volume plus a mean above the selected population's ID-weighted average.

Run `python analysis.py results` to regenerate comparative tables, including service-mix residuals, sensitivity tests and rank stability. For the separate private audit, pass the exact assignment CSV and the [public Maven ZIP](https://maven-datasets.s3.amazonaws.com/US+Candy+Distributor/US+Candy+Distributor.zip) as arguments. Keep the originals outside the repository.

```bash
python audit.py "../Nassau Candy Distributor.csv" "../US Candy Distributor.zip"
python prepare.py "../Nassau Candy Distributor.csv" "../US Candy Distributor.zip"
```

The rebuild verifies SHA-256 fingerprints and the reconciliation before writing the public example. It groups the public reference, reproduces the supplied order-year convention (2021/22 → 2024, 2023/24 → 2025), and excludes source identifiers, cities, postcodes and customer fields. Dates, categories and quantities may still match public records. This procedure is specific to these datasets.

## Sources

- [Unified Mentor project 28357](https://projects.unifiedmentor.com/project_instructions?id=28357) supplied the project definitions, factory coordinates and product associations.
- [Maven Analytics, US Candy Distributor](https://mavenanalytics.io/data-playground/us-candy-distributor), listed as public domain. The included case is derived from its public sales and lookup tables. The five factory coordinates are case reference points, not independently surveyed facilities.
- [US Atlas 3, states-10m.json](https://github.com/topojson/us-atlas), based on US Census geometry. See `data/US-Atlas-LICENSE.txt`.
