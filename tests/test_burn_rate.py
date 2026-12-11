import json
import unittest

from slo import burn_rate as engine

SLO = {"name": "checkout", "objective": 99.9, "window_days": 28,
       "indicator": "availability", "fast_burn": 14.4, "slow_burn": 6.0}


def slo(**overrides):
    doc = dict(SLO)
    doc.update(overrides)
    return doc


class TestValidation(unittest.TestCase):
    def test_clean(self):
        self.assertEqual(engine.validate_slo(SLO), [])

    def test_not_a_dict(self):
        self.assertEqual(engine.validate_slo([]), ["SLO document must be a JSON object"])

    def test_missing_name(self):
        self.assertTrue(any("name" in p for p in engine.validate_slo(slo(name=" "))))

    def test_objective_out_of_range(self):
        self.assertTrue(any("objective" in p for p in engine.validate_slo(slo(objective=100))))
        self.assertTrue(any("objective" in p for p in engine.validate_slo(slo(objective=0))))

    def test_objective_not_a_number(self):
        self.assertTrue(any("objective" in p for p in engine.validate_slo(slo(objective="99.9"))))

    def test_window_must_be_known(self):
        self.assertTrue(any("window_days" in p for p in engine.validate_slo(slo(window_days=3))))

    def test_indicator_must_be_known(self):
        self.assertTrue(any("indicator" in p for p in engine.validate_slo(slo(indicator="throughput"))))

    def test_burn_thresholds(self):
        self.assertTrue(any("fast_burn" in p for p in engine.validate_slo(slo(fast_burn=1))))
        self.assertTrue(any("slow_burn" in p for p in engine.validate_slo(slo(slow_burn=0.5))))

    def test_fast_must_exceed_slow(self):
        self.assertTrue(any("higher" in p for p in engine.validate_slo(slo(fast_burn=3.0, slow_burn=6.0))))


class TestArithmetic(unittest.TestCase):
    def test_allowed_bad_fraction(self):
        self.assertAlmostEqual(engine.allowed_bad_fraction(99.9), 0.001)
        self.assertAlmostEqual(engine.allowed_bad_fraction(99), 0.01)

    def test_budget_minutes(self):
        self.assertAlmostEqual(engine.budget_minutes(99.9, 28), 40.32, places=2)
        self.assertAlmostEqual(engine.budget_minutes(99, 1), 14.4, places=2)

    def test_burn_rate_at_sustainable_spend(self):
        # 99.9% objective, exactly 0.1% failures -> burn rate 1.0
        self.assertAlmostEqual(engine.burn_rate(99.9, 100000, 100), 1.0, places=6)

    def test_burn_rate_twice_sustainable(self):
        self.assertAlmostEqual(engine.burn_rate(99.9, 100000, 200), 2.0, places=6)

    def test_error_budget_remaining(self):
        self.assertAlmostEqual(engine.error_budget_remaining(99.9, 100000, 50), 0.5, places=6)

    def test_budget_exhausted_floors_at_zero(self):
        self.assertEqual(engine.error_budget_remaining(99.9, 1000, 100), 0.0)

    def test_rejects_empty_window(self):
        with self.assertRaises(ValueError):
            engine.burn_rate(99.9, 0, 0)

    def test_rejects_more_bad_than_total(self):
        with self.assertRaises(ValueError):
            engine.error_budget_remaining(99.9, 10, 11)

    def test_rejects_no_budget_objective(self):
        with self.assertRaises(ValueError):
            engine.burn_rate(100, 10, 0)


class TestDecisions(unittest.TestCase):
    def test_both_windows_hot_pages(self):
        self.assertEqual(engine.multiwindow_alert(20, 8, 14.4, 6.0), "page")

    def test_fast_only_does_not_page(self):
        self.assertEqual(engine.multiwindow_alert(20, 2, 14.4, 6.0), "ok")

    def test_slow_only_opens_ticket(self):
        self.assertEqual(engine.multiwindow_alert(2, 7, 14.4, 6.0), "ticket")

    def test_quiet(self):
        self.assertEqual(engine.multiwindow_alert(0.1, 0.2, 14.4, 6.0), "ok")


class TestHandle(unittest.TestCase):
    def test_invalid_json(self):
        self.assertEqual(engine.handle("{")["error"], "invalid JSON")

    def test_non_object(self):
        self.assertEqual(engine.handle("3")["error"], "document must be a JSON object")

    def test_sample_document_passes(self):
        doc = json.dumps({"slo": SLO, "observed": {"total_events": 200000, "bad_events": 260}})
        out = engine.handle(doc)
        self.assertEqual(out["verdict"], "pass")
        self.assertEqual(out["result"]["name"], "checkout")
        self.assertGreater(out["result"]["burn_rate"], 1.0)

    def test_bad_slo_fails(self):
        doc = json.dumps({"slo": slo(objective=101), "observed": {"total_events": 10, "bad_events": 1}})
        self.assertEqual(engine.handle(doc)["verdict"], "fail")

    def test_two_windows_decide_the_page(self):
        doc = json.dumps({
            "slo": SLO,
            "observed_fast": {"total_events": 5000, "bad_events": 100},
            "observed_slow": {"total_events": 200000, "bad_events": 2000},
        })
        out = engine.handle(doc)
        self.assertEqual(out["result"]["decision"], "page")
        self.assertGreater(out["result"]["slow_burn_rate"], 1.0)

    def test_missing_observed(self):
        doc = json.dumps({"slo": SLO})
        self.assertIn("error", engine.handle(doc))


if __name__ == "__main__":
    unittest.main()
