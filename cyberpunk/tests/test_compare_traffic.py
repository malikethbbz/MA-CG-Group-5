import unittest

from traffic_base.agent import Car, Traffic_Light
from traffic_base.compare_traffic import next_cell_only, run_trial
from traffic_base.model import CityModel


class CompareTrafficTests(unittest.TestCase):
    def test_baseline_and_crossing_rule_reject_an_occupied_next_cell(self):
        model = CityModel(0)
        start = model.spawn_points[0]
        destination = model.reachable_destinations[start][0]
        car = Car(model, model.grid[start], destination)
        next_position = car.route[1]
        blocker = Car(model, model.grid[next_position], destination)
        self.assertEqual(car._movement_block(next_position), "traffic")
        self.assertEqual(next_cell_only(car, next_position), "traffic")
        blocker.remove()
        light = Traffic_Light(model, model.grid[next_position], state=False)
        self.assertEqual(next_cell_only(car, next_position), "signal")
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
