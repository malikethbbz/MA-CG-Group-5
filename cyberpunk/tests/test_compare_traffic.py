import unittest

from traffic_base.agent import Car, Traffic_Light
from traffic_base.compare_traffic import next_cell_only, run_trial
from traffic_base.model import CityModel


class CompareTrafficTests(unittest.TestCase):
    def test_baseline_checks_the_next_cell_but_not_a_blocked_exit(self):
        model = CityModel(0)
        car = Car(model, model.grid[(6, 16)], (11, 13))
        blocker = Car(model, model.grid[(9, 16)], (11, 13))
        self.assertEqual(car._movement_block((7, 16)), "traffic")
        self.assertIsNone(next_cell_only(car, (7, 16)))
        blocker.cell = model.grid[(7, 16)]
        self.assertEqual(next_cell_only(car, (7, 16)), "traffic")
        blocker.remove()
        light = Traffic_Light(model, model.grid[(7, 16)], state=False)
        self.assertEqual(next_cell_only(car, (7, 16)), "signal")
        light.remove()

    def test_comparison_uses_same_trip_demand(self):
        baseline = run_trial(1, crossing_rule=False, cars=2)
        improved = run_trial(1, crossing_rule=True, cars=2)
        self.assertFalse(baseline.running)
        self.assertFalse(improved.running)
        self.assertEqual(baseline.demand, improved.demand)
        self.assertEqual(baseline.cars_arrived, 2)
        self.assertEqual(improved.cars_arrived, 2)


if __name__ == "__main__":
    unittest.main()
