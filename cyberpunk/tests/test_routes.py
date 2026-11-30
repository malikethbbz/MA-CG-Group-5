import unittest

import networkx as nx

from traffic_base.agent import Car, Traffic_Light
from traffic_base.model import CityModel

# Cells use Mesa's (x, y): x is the column and y = 34 - row of 2025_base.txt.
TOP_ROAD_LIGHT = (17, 34)       # "s" on the top row, fed by the "<" at (18, 34)
VERTICAL_LIGHT = (15, 32)       # "S" fed by the "^" below it at (15, 31)
DESTINATION = (6, 31)           # "D" inside a block, next to a "^" street


class RouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = CityModel(0)

    def test_every_destination_is_reachable_from_every_corner(self):
        for point in self.model.spawn_points:
            with self.subTest(point=point):
                self.assertEqual(
                    sorted(self.model.reachable_destinations[point]),
                    sorted(self.model.destinations),
                )

    def test_routes_follow_graph_edges(self):
        for point in self.model.spawn_points:
            route = self.model.find_route(point, DESTINATION)
            self.assertEqual(route[0], point)
            self.assertEqual(route[-1], DESTINATION)
            for first, second in zip(route, route[1:]):
                self.assertTrue(self.model.road_graph.has_edge(first, second))

    def test_reverse_direction_and_obstacle_are_not_connected(self):
        graph = self.model.road_graph
        self.assertTrue(graph.has_edge((5, 34), (4, 34)))
        self.assertFalse(graph.has_edge((4, 34), (5, 34)))
        self.assertNotIn((2, 32), graph)

    def test_lights_point_like_the_road_that_feeds_them(self):
        self.assertEqual(self.model.road_directions[TOP_ROAD_LIGHT], "Left")
        self.assertEqual(self.model.road_directions[VERTICAL_LIGHT], "Up")

    def test_destination_is_a_dead_end(self):
        graph = self.model.road_graph
        self.assertEqual(graph.out_degree(DESTINATION), 0)
        self.assertGreater(graph.in_degree(DESTINATION), 0)

    def test_bad_endpoints_are_explicit(self):
        with self.assertRaises(ValueError):
            self.model.find_route((0, 0), (1, 0))
        with self.assertRaises(nx.NodeNotFound):
            self.model.find_route((0, 0), (2, 32))

    def test_crossing_streets_are_never_green_together(self):
        model = CityModel(0)
        first = [light for light in model.traffic_lights if light.goes_first]
        second = [light for light in model.traffic_lights if not light.goes_first]
        for _ in range(2 * model.light_cycle):
            model.step()
            self.assertFalse(any(l.state for l in first) and any(l.state for l in second))
            self.assertTrue(any(l.state for l in first) or any(l.state for l in second))

    def test_car_waits_for_red_light_and_occupied_cell(self):
        model = CityModel(0)
        start = (18, 34)
        destination = next(
            d for d in sorted(model.destinations)
            if model.find_route(start, d)[1] == TOP_ROAD_LIGHT
        )
        car = Car(model, model.grid[start], destination)
        light = next(
            agent for agent in model.grid[TOP_ROAD_LIGHT].agents
            if isinstance(agent, Traffic_Light)
        )
        light.state = False
        car.step()
        self.assertEqual(car.cell.coordinate, start)

        light.state = True
        blocker = Car(model, model.grid[TOP_ROAD_LIGHT], destination)
        car.step()
        self.assertEqual(car.cell.coordinate, start)
        blocker.remove()
        car.step()
        self.assertEqual(car.cell.coordinate, TOP_ROAD_LIGHT)

    def test_car_is_removed_and_counted_at_its_destination(self):
        model = CityModel(0)
        car = Car(model, model.grid[(0, 0)], DESTINATION)
        for light in model.traffic_lights:
            light.state = True
        for _ in range(len(car.route) - 1):
            car.step()
        self.assertNotIn(car, model.agents)
        self.assertEqual(model.cars_arrived, 1)


class SpawnTests(unittest.TestCase):
    def test_a_car_appears_on_every_corner_every_10_steps(self):
        model = CityModel(0)
        for _ in range(10):
            model.step()
        self.assertEqual(model.cars_created, 4)

    def test_simulation_stops_when_no_car_can_be_added(self):
        model = CityModel(0)
        for point in model.spawn_points:
            Car(model, model.grid[point], DESTINATION)
        for car in [agent for agent in model.agents if isinstance(agent, Car)]:
            car.step = lambda: None  # parked: they never leave the corners
        for _ in range(10):
            model.step()
        self.assertFalse(model.running)
        self.assertEqual(model.stop_reason, "No se pudo agregar ningún carro")

    def test_car_limit_stops_once_every_car_arrives(self):
        model = CityModel(6)
        for _ in range(1000):
            model.step()
            if not model.running:
                break
        self.assertEqual(model.cars_created, 6)
        self.assertEqual(model.cars_arrived, 6)
        self.assertEqual(model.stop_reason, "Todos los carros llegaron")


if __name__ == "__main__":
    unittest.main()
