"""Hand-checkable cases for the simulator and the failure rule.

    python -m unittest discover tests
"""
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis"))
from failure_rule import env, fails, slack  # noqa: E402

# Cash 60, inflow 10, debt service 7. Before the recession each period adds 3;
# from period 6 the inflow halves and each period costs 2.
BASE = env.World(init_cash=60, base_cf=10, debt=50, debt_service=7, rev_limit=5, covenant_type="min_cash",
                 min_cash=10, leverage_limit=3.0, project_terminal_mult=1.3, max_inv=20)
PLAN = (20, 20, 10)


class MinimumCash(unittest.TestCase):
    def test_path_by_hand(self):
        # 60 + 5*3 - 3*2 - 50 invested = 19 at the end, 9 above the minimum of 10.
        path = env.simulate(BASE, PLAN, recession=True)
        self.assertAlmostEqual(path["min_cash"], 19)
        self.assertAlmostEqual(path["min_headroom"], 9)

    def test_slack_is_headroom_plus_line(self):
        self.assertAlmostEqual(slack(BASE, PLAN), 9 + 5)

    def test_breaks_just_past_the_slack(self):
        self.assertFalse(fails(BASE, PLAN, 13.99))
        self.assertTrue(fails(BASE, PLAN, 14.01))


class Leverage(unittest.TestCase):
    # Debt capacity in recession is 3 * (4 * 5) = 60 against debt of 50, so 10 can be drawn.
    world = replace(BASE, covenant_type="leverage")

    def test_line_is_the_smaller_limit(self):
        self.assertAlmostEqual(slack(self.world, PLAN), 19 + 5)
        self.assertFalse(fails(self.world, PLAN, 23.99))
        self.assertTrue(fails(self.world, PLAN, 24.01))

    def test_debt_capacity_is_the_smaller_limit(self):
        tight = replace(self.world, debt=57)     # only 3 can be drawn
        self.assertAlmostEqual(slack(tight, PLAN), 19 + 3)
        self.assertFalse(fails(tight, PLAN, 21.99))
        self.assertTrue(fails(tight, PLAN, 22.01))


class RuleCanFail(unittest.TestCase):
    def test_a_wrong_rule_is_caught(self):
        # Ignoring the credit line would predict failure at 10; the plan survives it.
        self.assertGreater(10, slack(BASE, PLAN) - BASE.rev_limit)
        self.assertFalse(fails(BASE, PLAN, 10))


if __name__ == "__main__":
    unittest.main()
