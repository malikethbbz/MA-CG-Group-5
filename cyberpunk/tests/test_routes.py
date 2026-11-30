import unittest

import networkx as nx

from traffic_base.agent import Car, Destination, DIRECTION_OFFSETS, Road, Traffic_Light
from traffic_base.model import CityModel


class RouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = CityModel(0)

    def test_official_map_dimensions_and_shared_spawn(self):
        self.assertEqual((self.model.width, self.model.height), (36, 35))
        self.assertEqual(self.model.spawn_points, [(3, 30)])
        self.assertEqual(self.model.grid[(3, 30)].coordinate, (3, 30))
        self.assertTrue(any(
            isinstance(agent, Road) for agent in self.model.grid[(3, 30)].agents
        ))
        self.assertEqual(
            (self.model.map_rows[18][17], self.model.map_rows[18][18],
             self.model.map_rows[19][17], self.model.map_rows[19][18]),
            ("#", "#", "#", "#"),
        )

    def test_road_edges_follow_source_direction_and_allow_turns(self):
        graph = self.model.road_graph
        self.assertTrue(graph.has_edge((3, 30), (4, 30)))
        self.assertFalse(graph.has_edge((4, 30), (3, 30)))

        route = self.model.find_route((3, 30), (7, 23))
        directions = []
        for first, second in zip(route, route[1:]):
            delta = (second[0] - first[0], second[1] - first[1])
            direction = next(
                name for name, offset in DIRECTION_OFFSETS.items()
                if offset == delta
            )
            directions.append(direction)
            self.assertIn(direction, graph.nodes[first]["directions"])
        self.assertIn("Down", directions)
        self.assertIn("Left", directions)

    def test_destinations_are_reached_from_adjacent_street_cells(self):
        destination_cells = {
            cell.coordinate
            for cell in self.model.grid.all_cells.cells
            if any(isinstance(agent, Destination) for agent in cell.agents)
        }
        start = self.model.spawn_points[0]
        targets = self.model.reachable_destinations[start]
        self.assertEqual(len(targets), 4)

        for target in targets:
            with self.subTest(target=target):
                self.assertTrue(self.model.road_graph.nodes[target]["destination"])
                self.assertTrue(nx.has_path(self.model.road_graph, start, target))
                self.assertTrue(any(
                    abs(target[0] - x) + abs(target[1] - y) == 1
                    for x, y in destination_cells
                ))
                self.assertTrue(
                    self.model.map_rows[self.model.height - target[1] - 1][target[0]]
                    != "#"
                )

        self.assertEqual(len(self.model.traffic_lights), 48)
        self.assertFalse(destination_cells & set(self.model.road_graph))

    def test_signals_and_crossing_overlays_match_the_map(self):
        self.assertEqual(len(self.model.traffic_lights), 48)
        self.assertEqual(len(set(self.model.intersections_by_cell.values())), 7)
        for point, crossing in self.model.intersections_by_cell.items():
            with self.subTest(point=point):
                self.assertEqual(len(crossing), 4)
                self.assertIn(point, self.model.road_graph)
                self.assertNotEqual(
                    self.model.map_rows[self.model.height - point[1] - 1][point[0]],
                    "#",
                )

    def test_red_light_stops_a_car_until_the_route_opens(self):
        start = self.model.spawn_points[0]
        destination = (29, 33)
        model = CityModel(0)
        car = Car(model, model.grid[start], destination)
        route = car.route
        for light in model.traffic_lights:
            light.state = True

        signal_index = next(
            index for index, point in enumerate(route[1:], start=1)
            if any(isinstance(agent, Traffic_Light) for agent in model.grid[point].agents)
        )
        for _ in range(signal_index - 1):
            car.step()
        signal_cell = model.grid[route[signal_index]]
        light = next(
            agent for agent in signal_cell.agents
            if isinstance(agent, Traffic_Light)
        )
        light.state = False
        car.step()
        self.assertEqual(car.cell.coordinate, route[signal_index - 1])
        self.assertEqual(model.signal_wait_steps, 1)

        light.state = True
        car.step()
        self.assertEqual(car.cell.coordinate, route[signal_index])

    def test_cars_spawn_sequentially_at_the_same_point(self):
        model = CityModel(2)
        spawn = model.spawn_points[0]
        destination = model.reachable_destinations[spawn][0]
        first = Car(model, model.grid[spawn], destination)
        self.assertFalse(model._spawn_car())
        first.remove()

        self.assertTrue(model._spawn_car())
        second = next(agent for agent in model.agents if isinstance(agent, Car))
        self.assertEqual(second.cell.coordinate, spawn)

    def test_multiple_cars_complete_their_trips(self):
        model = CityModel(8)
        maximum_active_cars = 0
        for _ in range(1000):
            if not model.running:
                break
            model.step()
            maximum_active_cars = max(
                maximum_active_cars,
                sum(isinstance(agent, Car) for agent in model.agents),
            )

        self.assertFalse(model.running)
        self.assertEqual(model.cars_created, 8)
        self.assertEqual(model.cars_arrived, 8)
        self.assertGreater(maximum_active_cars, 1)
        self.assertFalse(any(isinstance(agent, Car) for agent in model.agents))

    def test_invalid_destinations_are_explicit(self):
        with self.assertRaises(ValueError):
            self.model.find_route((3, 30), (4, 30))
        with self.assertRaises(nx.NodeNotFound):
            self.model.find_route((3, 30), (100, 100))


if __name__ == "__main__":
    unittest.main()
