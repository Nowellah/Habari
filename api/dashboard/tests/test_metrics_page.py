from django.test import TestCase


class MetricsPageTests(TestCase):
    def test_page_loads(self):
        self.assertEqual(self.client.get("/metrics").status_code, 200)

    def test_testbed_runs_are_listed_when_results_exist(self):
        from dashboard.views import _testbed_runs

        runs = _testbed_runs()
        for run in runs:
            self.assertGreaterEqual(run["serious"], run["caught"])
            self.assertEqual(run["serious"] - run["caught"], run["missed"])
        if runs:
            page = self.client.get("/metrics").content.decode()
            self.assertIn("Run on the Testbed workstation", page)
            self.assertIn(runs[0]["model"], page)
