"""Interactive smoke tests with the public demonstrator."""

import unittest
from streamlit.testing.v1 import AppTest


class TestDashboard(unittest.TestCase):
    def spin(self):
        self.app.run()
        self.assertFalse(len(self.app.exception), self.app.exception)

    def test_flow(self):
        a = self.app = AppTest.from_file("app.py", default_timeout=35)
        self.spin()
        self.assertEqual(a.metric[0].value, "8,389")
        a.slider(key="limitScenario").set_value(4)
        self.spin()
        self.assertEqual(a.metric[3].value, "39.8%")
        a.multiselect(key="Mode").select("Same Day")
        self.spin()
        self.assertEqual(a.metric[0].value, "440")
        a.selectbox(key="basis").set_value("Screened")
        self.spin()
        self.assertEqual(a.metric[2].value, "—")
        a.button(key="reset").click()
        self.spin()
        self.assertEqual(a.metric[0].value, "8,389")
        a.selectbox(key="country").set_value("Canada")
        a.radio(key="level").set_value("Region")
        self.spin()
        self.assertEqual(a.metric[0].value, "160")
        a.selectbox(key="basis").set_value("Recorded")
        self.spin()
        self.assertEqual(a.metric[2].value, "1,296.27 d")
        a.multiselect(key="State").select("Ontario")
        self.spin()
        self.assertEqual(a.metric[0].value, "41")
