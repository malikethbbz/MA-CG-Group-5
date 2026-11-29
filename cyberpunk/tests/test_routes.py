import unittest

import networkx as nx

from traffic_base.agent import Car, Traffic_Light
from traffic_base.model import CityModel


class RouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = CityModel(0)

    def test_routes_from_both_start_points(self):
        cases = [
            ((0, 14), (6, 14)),
            ((0, 14), (1, 11)),
            ((15, 1), (12, 1)),
        ]
        for start, destination in cases:
            with self.subTest(start=start, destination=destination):
                route = self.model.find_route(start, destination)
                self.assertEqual(route[0], start)
                self.assertEqual(route[-1], destination)
                self.assertTrue(
                    all(
                        self.model.road_graph.has_edge(first, second)
                        for first, second in zip(route, route[1:])
                    )
                )

    def test_turn_is_allowed_at_a_shared_road_cell(self):
        route = self.model.find_route((0, 14), (1, 11))
        self.assertEqual(route[:3], [(0, 14), (1, 14), (1, 13)])

    def test_reverse_direction_and_obstacle_are_not_connected(self):
        graph = self.model.road_graph
        self.assertTrue(graph.has_edge((2, 14), (3, 14)))
        self.assertFalse(graph.has_edge((3, 14), (2, 14)))
        self.assertNotIn((3, 12), graph)

    def test_intersections_preserve_vertical_and_horizontal_directions(self):
        graph = self.model.road_graph
        self.assertTrue(graph.has_edge((7, 9), (7, 8)))
        self.assertTrue(graph.has_edge((7, 8), (7, 7)))
        self.assertTrue(graph.has_edge((7, 7), (7, 6)))
        self.assertTrue(graph.has_edge((7, 8), (8, 8)))
        self.assertFalse(graph.has_edge((7, 8), (7, 9)))

    def test_route_can_turn_and_cross_between_streets(self):
        route = self.model.find_route((1, 9), (8, 7))
        self.assertIn((13, 8), route)
        self.assertIn((13, 7), route)
        self.assertEqual(route[-1], (8, 7))

    def test_route_can_pass_through_another_destination(self):
        route = self.model.find_route((0, 14), (8, 7))
        self.assertIn((1, 11), route[:-1])

    def test_bad_endpoints_are_explicit(self):
        with self.assertRaises(ValueError):
            self.model.find_route((0, 14), (2, 14))
        with self.assertRaises(nx.NodeNotFound):
            self.model.find_route((0, 15), (6, 14))

    def test_car_follows_turn_and_only_stops_at_assigned_destination(self):
        model = CityModel(0)
        car = Car(model, model.grid[(0, 14)], (8, 7))
        for light in model.traffic_lights:
            light.state = True
        for _ in range(len(car.route) - 1):
            previous = car.cell.coordinate
            car.step()
            if car in model.agents:
                self.assertEqual(car.cell.coordinate, car.route[car.route_index])
                if car.cell.coordinate == (1, 13):
                    self.assertEqual(previous, (1, 14))
                    self.assertEqual(car.direction, "Down")
                if car.cell.coordinate == (1, 11):
                    self.assertNotEqual(car.destination, car.cell.coordinate)
        self.assertNotIn(car, model.agents)

    def test_car_waits_for_red_light_and_occupied_cell(self):
        model = CityModel(0)
        car = Car(model, model.grid[(0, 14)], (6, 14))
        target = model.grid[(1, 14)]
        light = next(agent for agent in target.agents if isinstance(agent, Traffic_Light))
        light.state = False
        car.step()
        self.assertEqual(car.cell.coordinate, (0, 14))
        self.assertEqual(car.route_index, 0)

        light.state = True
        blocker = Car(model, target, (6, 14))
        car.step()
        self.assertEqual(car.cell.coordinate, (0, 14))
        blocker.remove()
        car.step()
        self.assertEqual(car.cell.coordinate, (1, 14))

    def test_spawn_assigns_reachable_destinations(self):
        model = CityModel(6)
        for _ in range(120):
            model.step()
            for car in (agent for agent in model.agents if isinstance(agent, Car)):
                self.assertEqual(car.route[-1], car.destination)
                self.assertEqual(car.route[car.route_index], car.cell.coordinate)
        self.assertEqual(model.cars_created, 6)
        self.assertFalse(any(isinstance(agent, Car) for agent in model.agents))


if __name__ == "__main__":
    unittest.main()
