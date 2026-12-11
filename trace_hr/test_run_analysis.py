import unittest

import pandas as pd

from trace_hr.run_analysis import allocate_local, exact_budget, hamilton_quotas, random_proxy_trials, rank_select, stable_random_select


class AllocationInvariants(unittest.TestCase):
    def setUp(self):
        self.df = pd.DataFrame({
            "pin": [f"000000000000{i:02d}" for i in range(1, 9)],
            "township_code": ["01", "01", "02", "02", "03", "03", "04", "04"],
            "score": [1.0, 4.0, 4.0, None, 0.0, 3.0, None, 2.0],
        })

    def test_ceiling_budgets_do_not_underfill(self):
        self.assertEqual(exact_budget(101, 0.05), 6)
        self.assertEqual(exact_budget(100, 0.15), 15)
        self.assertEqual(exact_budget(100, 0.25), 25)

    def test_rank_selection_is_exact_and_deterministic_with_ties(self):
        first = rank_select(self.df, "score", 3, 2020, 7)
        second = rank_select(self.df, "score", 3, 2020, 7)
        self.assertEqual(first.tolist(), second.tolist())
        self.assertEqual(len(first), 3)
        self.assertEqual(set(first).intersection({1, 2}), {1, 2})

    def test_missing_scores_fill_budget_instead_of_underfilling(self):
        picked = rank_select(self.df, "score", 7, 2019, 9)
        self.assertEqual(len(picked), 7)
        self.assertEqual(len(set(picked)), 7)

    def test_hamilton_quotas_sum_exactly(self):
        groups = pd.Series(["01"] * 5 + ["02"] * 3 + ["03"] * 2)
        quotas = hamilton_quotas(groups, 4)
        self.assertEqual(sum(quotas.values()), 4)
        self.assertEqual(quotas["01"], 2)

    def test_township_proportional_allocation_sums_exactly(self):
        chosen = allocate_local(self.df, "score", 5, 2020, 11)
        self.assertEqual(len(chosen), 5)
        self.assertEqual(len(set(chosen.tolist())), 5)

    def test_random_selection_is_reproducible_and_without_replacement(self):
        a = stable_random_select(self.df, 4, 2019, 22)
        b = stable_random_select(self.df, 4, 2019, 22)
        self.assertEqual(a.tolist(), b.tolist())
        self.assertEqual(len(set(a.tolist())), 4)

    def test_random_proxy_draws_apply_budget_to_full_population(self):
        d = self.df.copy()
        d["current_sale_price"] = [100, None, 200, None, 300, None, 400, None]
        d["sale_abs_error_dollars"] = [10, None, 20, None, 30, None, 40, None]
        d["sale_abs_error_pct"] = [0.1, None, 0.1, None, 0.1, None, 0.1, None]
        result = random_proxy_trials(d, 4, 0.1, 20, 5)
        repeat = random_proxy_trials(d, 4, 0.1, 20, 5)
        self.assertEqual(len(result), 20)
        self.assertTrue(result.sale_match_coverage_pct.between(0, 100).all())
        self.assertTrue(result.equals(repeat))
        self.assertAlmostEqual(result.sale_match_coverage_pct.mean(), 50.0, delta=20.0)


if __name__ == "__main__":
    unittest.main()
