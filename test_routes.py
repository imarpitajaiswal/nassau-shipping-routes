import unittest
import pandas as pd
from routes import *
from geography import boundaries
import json


class TestRoutes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = read_case()
        cls.us = basis(cls.v[cls.v.Country.eq("United States")], "Scenario")
        cls.line = {
            "Row ID": 1,
            "Order ID": "T1",
            "Order Date": "28-02-2024",
            "Ship Date": "02-03-2024",
            "Ship Mode": "Standard Class",
            "Country/Region": "United States",
            "State/Province": "Texas",
            "Region": "Interior",
            "Product ID": "OTH-FIZ-56000",
            "Product Name": "Fizzy Lifting Drinks",
            "Division": "Sugar",
            "Units": 1,
            "Sales": 3.75,
            "Cost": 1.5,
            "Gross Profit": 2.25,
        }

    def test_totals(self):
        self.assertEqual(
            (len(self.us), len(self.v), self.us.Lines.sum(), self.v.Lines.sum()),
            (8389, 8549, 9994, 10194),
        )
        self.assertEqual((self.us.Days > 5).sum(), 1524)
        self.assertFalse(
            {"Order ID", "Customer ID", "Postal Code", "City", "Row ID"} & set(self.v)
        )

    def test_nonpositive_and_bad_fields(self):
        for k, v in [
            ("Order Date", "01/10/2024"),
            ("Ship Date", "24-02-2024"),
            ("Ship Date", None),
            ("Product ID", "?"),
            ("Product Name", "Wonka Gum"),
            ("Units", 1.2),
            ("Units", 0),
            ("Sales", -2),
            ("Sales", 0),
            ("Cost", float("inf")),
            ("Gross Profit", 999),
            ("State/Province", "  "),
            ("Order ID", None),
            ("Ship Mode", "Express?"),
        ]:
            with self.subTest(field=k, value=v), self.assertRaises(ValueError):
                validate(pd.DataFrame([{**self.line, k: v}]))

    def test_repeat_and_leap(self):
        a, b = validate(pd.DataFrame([self.line, {**self.line, "Row ID": 2}]))
        self.assertEqual((len(a), a.Gap.iloc[0], a.Units.iloc[0], b), (1, 3, 2, 0))
        self.assertEqual(a.Factory.iloc[0], "Sugar Shack")
        self.assertRaises(ValueError, validate, pd.DataFrame([self.line, self.line]))

    def test_profit(self):
        a, b = validate(pd.DataFrame([{**self.line, "Cost": 5, "Gross Profit": -1.25}]))
        self.assertEqual(b, 0)

    def test_mixed(self):
        good = {**self.line, "Row ID": 3, "Order ID": "T2"}
        for k, v in [("Region", "Gulf"), ("Units", -1), ("Cost", None)]:
            a, b = validate(
                pd.DataFrame([self.line, {**self.line, "Row ID": 2, k: v}, good])
            )
            self.assertEqual((len(a), b), (1, 2))

    def test_screen(self):
        s = summarise(basis(self.us, "Screened"), "Region", 5)
        self.assertEqual(s.Orders.sum(), 8389)
        self.assertTrue(s[["Mean", "SD", "Above", "Rate", "Score"]].isna().all().all())
        self.assertEqual(basis(self.v, "Recorded").Days.min(), 904)

    def test_threshold(self):
        t = self.us.iloc[:2].copy()
        t["Days"] = [5, 6]
        t["Mode"] = "test"
        self.assertEqual(summarise(t, "Mode", 5).Rate.iloc[0], 50)
        self.assertTrue(pd.isna(summarise(t.head(1), "Mode", 5).SD.iloc[0]))

    def test_volume(self):
        a = summarise(self.us, ["Factory", "State"])
        self.assertEqual((len(a), len(a[a.Orders >= 30])), (177, 54))
        self.assertEqual(
            tuple(t.State.iloc[0] for t in rankings(a)), ("Colorado", "Minnesota")
        )
        self.assertAlmostEqual(
            np.average(a.Mean, weights=a.Orders), self.us.Days.mean()
        )

    def test_geography(self):
        check_refs()
        b = boundaries(json.loads((ROOT / "data/states-10m.json").read_text()))
        self.assertTrue(set(self.us.State) <= set(a["State"] for a in b))
        self.assertEqual(len(b), 51)


if __name__ == "__main__":
    unittest.main()
