import unittest
from itertools import islice
from unittest.mock import patch

import networkx as nx

from traffic_base.agent import Car, Traffic_Light
from traffic_base.model import CityModel


class RouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = CityModel(0)

    def test_routes_from_both_start_points(self):
        cases = [
            ((0, 22), (5, 22)),
            ((0, 22), (4, 16)),
            ((23, 1), (17, 1)),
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
        route = self.model.find_route((0, 22), (4, 16))
        self.assertEqual(route[:3], [(0, 22), (1, 22), (1, 21)])

    def test_reverse_direction_and_obstacle_are_not_connected(self):
        graph = self.model.road_graph
        self.assertTrue(graph.has_edge((2, 22), (3, 22)))
        self.assertFalse(graph.has_edge((3, 22), (2, 22)))
        self.assertNotIn((3, 20), graph)

    def test_intersections_preserve_vertical_and_horizontal_directions(self):
        graph = self.model.road_graph
        self.assertTrue(graph.has_edge((7, 17), (7, 16)))
        self.assertTrue(graph.has_edge((7, 16), (7, 15)))
        self.assertTrue(graph.has_edge((7, 15), (7, 14)))
        self.assertTrue(graph.has_edge((7, 16), (8, 16)))
        self.assertFalse(graph.has_edge((7, 16), (7, 17)))

    def test_route_can_turn_and_cross_between_streets(self):
        route = self.model.find_route((0, 22), (4, 16))
        self.assertIn((1, 16), route)
        self.assertEqual(route[-1], (4, 16))

    def test_route_can_pass_through_another_destination(self):
        route = self.model.find_route((23, 1), (10, 2))
        self.assertIn((17, 1), route[:-1])

    def test_expanded_map_has_reachable_destinations_and_alternate_routes(self):
        self.assertEqual((self.model.width, self.model.height), (24, 24))
        graph = self.model.road_graph
        destinations = {
            point for point, data in graph.nodes(data=True) if data["destination"]
        }
        for start in self.model.spawn_points:
            with self.subTest(start=start):
                self.assertEqual(set(self.model.reachable_destinations[start]), destinations)
                routes = list(islice(nx.shortest_simple_paths(graph, start, (10, 10)), 2))
                self.assertEqual(len(routes), 2)
                self.assertNotEqual(routes[0], routes[1])

    def test_tower_circuit_is_connected_and_reachable_from_both_starts(self):
        graph = self.model.road_graph
        circuit = [
            (14, 10), (14, 11), (14, 12), (14, 13), (13, 13),
            (12, 13), (11, 13), (10, 13), (10, 12), (10, 11),
            (10, 10), (11, 10), (12, 10), (13, 10), (14, 10),
        ]
        self.assertTrue(all(graph.has_edge(a, b) for a, b in zip(circuit, circuit[1:])))
        for start in self.model.spawn_points:
            with self.subTest(start=start):
                route = self.model.find_route(start, (11, 13))
                self.assertIn((12, 13), route)
                self.assertTrue(all(nx.has_path(graph, start, point) for point in circuit))
        destinations = self.model.reachable_destinations[self.model.spawn_points[0]]
        self.assertTrue(all(nx.has_path(graph, circuit[0], point) for point in destinations))
        for row in (11, 12):
            for column in (11, 12):
                self.assertEqual(self.model.map_rows[row][column], "#")

    def test_car_reaches_the_tower_destination(self):
        model = CityModel(0)
        car = Car(model, model.grid[model.spawn_points[0]], (11, 13))
        for light in model.traffic_lights:
            light.state = True
        visited = []
        for _ in range(len(car.route) - 1):
            car.step()
            if car in model.agents:
                visited.append(car.cell.coordinate)
        self.assertIn((12, 13), visited)
        self.assertNotIn(car, model.agents)

    def test_bad_endpoints_are_explicit(self):
        with self.assertRaises(ValueError):
            self.model.find_route((0, 22), (2, 22))
        with self.assertRaises(nx.NodeNotFound):
            self.model.find_route((0, 23), (5, 22))

    def test_car_follows_turn_and_only_stops_at_assigned_destination(self):
        model = CityModel(0)
        car = Car(model, model.grid[(23, 1)], (10, 2))
        for light in model.traffic_lights:
            light.state = True
        for _ in range(len(car.route) - 1):
            previous = car.cell.coordinate
            car.step()
            if car in model.agents:
                self.assertEqual(car.cell.coordinate, car.route[car.route_index])
                if car.cell.coordinate == (8, 2):
                    self.assertEqual(previous, (8, 1))
                    self.assertEqual(car.direction, "Up")
                if car.cell.coordinate == (17, 1):
                    self.assertNotEqual(car.destination, car.cell.coordinate)
        self.assertNotIn(car, model.agents)

    def test_car_waits_for_red_light_and_occupied_cell(self):
        model = CityModel(0)
        car = Car(model, model.grid[(2, 22)], (5, 22))
        target = model.grid[(3, 22)]
        light = next(agent for agent in target.agents if isinstance(agent, Traffic_Light))
        light.state = False
        car.step()
        self.assertEqual(car.cell.coordinate, (2, 22))
        self.assertEqual(car.route_index, 0)
        self.assertEqual(model.signal_wait_steps, 1)
        self.assertEqual(model.intersection_wait_steps, 1)

        light.state = True
        blocker = Car(model, target, (5, 22))
        car.step()
        self.assertEqual(car.cell.coordinate, (2, 22))
        blocker.remove()
        car.step()
        self.assertEqual(car.cell.coordinate, (3, 22))

    def test_metrics_count_waits_and_completed_trip(self):
        model = CityModel(0)
        car = Car(model, model.grid[(4, 22)], (5, 22))
        light = Traffic_Light(model, model.grid[(5, 22)], state=False)
        car.step()
        car.step()
        light.state = True
        blocker = Car(model, model.grid[(5, 22)], (10, 10))
        car.step()
        blocker.remove()
        car.step()
        self.assertNotIn(car, model.agents)
        self.assertEqual(model.signal_wait_steps, 2)
        self.assertEqual(model.traffic_wait_steps, 1)
        self.assertEqual(model.intersection_wait_steps, 0)
        self.assertEqual(model.cars_arrived, 1)
        self.assertEqual(model.completed_trip_steps, 4)

    def test_new_horizontal_and_vertical_signals_stop_cars(self):
        cases = [
            ((5, 16), (10, 10), (6, 16)),
            ((7, 18), (4, 16), (7, 17)),
        ]
        for start, destination, signal in cases:
            with self.subTest(signal=signal):
                model = CityModel(0)
                car = Car(model, model.grid[start], destination)
                light = next(
                    agent for agent in model.grid[signal].agents
                    if isinstance(agent, Traffic_Light)
                )
                self.assertEqual(car.route[1], signal)
                light.state = False
                car.step()
                self.assertEqual(car.cell.coordinate, start)
                light.state = True
                car.step()
                self.assertEqual(car.cell.coordinate, signal)

    def test_coordinated_signals_alternate_with_all_red_clearance(self):
        model = CityModel(8)
        self.assertEqual(len(model.signal_groups), 4)
        for group in model.signal_groups:
            self.assertEqual(len(group["horizontal"]), 2)
            self.assertEqual(len(group["vertical"]), 2)
            entrances = set()
            for light in group["horizontal"] + group["vertical"]:
                successors = list(model.road_graph.successors(light.cell.coordinate))
                self.assertEqual(len(successors), 1)
                self.assertEqual(len(model.road_graph.nodes[successors[0]]["directions"]), 2)
                entrances.add(successors[0])
            self.assertEqual(len(entrances), 2)
            first, second = sorted(entrances)
            self.assertEqual(abs(first[0] - second[0]), 1)
            self.assertEqual(abs(first[1] - second[1]), 1)
        expected = {
            0: (True, False), 8: (False, False), 10: (False, True),
            18: (False, False), 20: (True, False),
        }
        with patch.object(Car, "step"):
            for step in range(41):
                for group in model.signal_groups:
                    horizontal = {light.state for light in group["horizontal"]}
                    vertical = {light.state for light in group["vertical"]}
                    self.assertEqual(len(horizontal), 1)
                    self.assertEqual(len(vertical), 1)
                    states = (horizontal.pop(), vertical.pop())
                    self.assertNotEqual(states, (True, True))
                    if step % 20 in expected:
                        self.assertEqual(states, expected[step % 20])
                if step < 40:
                    model.step()

    def test_car_waits_then_advances_when_its_coordinated_light_changes(self):
        model = CityModel(1)
        model.accepting_cars = False
        car = Car(model, model.grid[(7, 18)], (4, 16))
        for _ in range(9):
            model.step()
            self.assertEqual(car.cell.coordinate, (7, 18))
        model.step()
        self.assertEqual(car.cell.coordinate, (7, 17))

    def test_car_waits_before_crossing_with_an_occupied_exit(self):
        model = CityModel(0)
        car = Car(model, model.grid[(6, 16)], (11, 13))
        blocker = Car(model, model.grid[(9, 16)], (11, 13))
        self.assertEqual(car.route[:4], [(6, 16), (7, 16), (8, 16), (9, 16)])
        for _ in range(2):
            car.step()
            self.assertEqual(car.cell.coordinate, (6, 16))
        blocker.remove()
        car.step()
        self.assertEqual(car.cell.coordinate, (7, 16))

    def test_crossing_allows_the_first_car_to_exit_before_another_enters(self):
        model = CityModel(0)
        first = Car(model, model.grid[(6, 16)], (11, 13))
        second = Car(model, model.grid[(8, 14)], (4, 16))
        first.step()
        second.step()
        self.assertEqual(first.cell.coordinate, (7, 16))
        self.assertEqual(second.cell.coordinate, (8, 14))
        self.assertTrue(model.exit_reserved((9, 16)))
        first.step()
        first.step()
        self.assertEqual(first.cell.coordinate, (9, 16))
        self.assertFalse(model.exit_reserved((9, 16)))
        second.step()
        self.assertEqual(second.cell.coordinate, (8, 15))

    def test_car_waits_if_exit_light_will_change_before_it_can_clear_crossing(self):
        model = CityModel(1)
        model.accepting_cars = False
        car = Car(model, model.grid[(0, 22)], (5, 22))
        light = next(
            agent for agent in model.grid[(3, 22)].agents
            if isinstance(agent, Traffic_Light)
        )
        light.state = True
        model.steps = 13
        model.step()
        self.assertEqual(car.cell.coordinate, (0, 22))
        for _ in range(16):
            model.step()
            self.assertEqual(car.cell.coordinate, (0, 22))
        model.step()
        self.assertEqual(car.cell.coordinate, (1, 22))

    def test_car_reroutes_after_a_persistent_blockage(self):
        model = CityModel(0)
        car = Car(model, model.grid[(1, 22)], (10, 10))
        blocker = Car(model, model.grid[(2, 22)], (10, 10))
        original_route = car.route[:]
        for _ in range(2):
            car.step()
            self.assertEqual(car.cell.coordinate, (1, 22))
            self.assertEqual(car.route, original_route)

        car.step()
        self.assertEqual(car.cell.coordinate, (1, 21))
        self.assertEqual(car.direction, "Down")
        self.assertEqual(car.destination, (10, 10))
        self.assertNotIn(blocker.cell.coordinate, car.route)
        self.assertEqual(car.route[car.route_index], car.cell.coordinate)
        self.assertTrue(all(
            model.road_graph.has_edge(first, second)
            for first, second in zip(car.route, car.route[1:])
        ))
        self.assertIn(blocker.cell.coordinate, model.road_graph)

    def test_car_waits_when_alternatives_are_blocked_then_retries(self):
        model = CityModel(0)
        car = Car(model, model.grid[(1, 22)], (10, 10))
        blocker = Car(model, model.grid[(2, 22)], (10, 10))
        other_blocker = Car(model, model.grid[(1, 21)], (10, 10))
        for _ in range(6):
            car.step()
            self.assertEqual(car.cell.coordinate, (1, 22))
        other_blocker.remove()
        for _ in range(3):
            car.step()
        self.assertEqual(car.cell.coordinate, (1, 21))
        self.assertEqual(blocker.cell.coordinate, (2, 22))

    def test_car_respects_red_light_on_the_alternative_route(self):
        model = CityModel(0)
        car = Car(model, model.grid[(1, 22)], (10, 10))
        Car(model, model.grid[(2, 22)], (10, 10))
        light = Traffic_Light(model, model.grid[(1, 21)], state=False)
        for _ in range(6):
            car.step()
        self.assertEqual(car.cell.coordinate, (1, 22))
        self.assertEqual(car.route[1], (1, 21))
        light.state = True
        car.step()
        self.assertEqual(car.cell.coordinate, (1, 21))

    def test_car_waits_if_its_destination_is_occupied(self):
        model = CityModel(0)
        car = Car(model, model.grid[(4, 22)], (5, 22))
        blocker = Car(model, model.grid[(5, 22)], (10, 10))
        for _ in range(6):
            car.step()
            self.assertEqual(car.cell.coordinate, (4, 22))
        blocker.remove()
        car.step()
        self.assertNotIn(car, model.agents)

    def test_spawn_assigns_reachable_destinations(self):
        model = CityModel(6)
        for _ in range(300):
            model.step()
            for car in (agent for agent in model.agents if isinstance(agent, Car)):
                self.assertEqual(car.route[-1], car.destination)
                self.assertEqual(car.route[car.route_index], car.cell.coordinate)
        self.assertEqual(model.cars_created, 6)
        self.assertFalse(any(isinstance(agent, Car) for agent in model.agents))

    def test_new_cars_do_not_repeat_the_previous_destination(self):
        model = CityModel(20)
        destinations = []
        for _ in range(20):
            self.assertTrue(model._spawn_car())
            car = next(agent for agent in model.agents if isinstance(agent, Car))
            destinations.append(car.destination)
            self.assertIn(car.destination, model.reachable_destinations[car.cell.coordinate])
            car.remove()
        self.assertTrue(all(first != second for first, second in zip(destinations, destinations[1:])))

    def test_limit_stops_new_cars_but_allows_existing_car_to_finish(self):
        model = CityModel(1)
        while model.accepting_cars:
            model.step()
        self.assertEqual(model.stop_reason, "limit")
        self.assertEqual(model.cars_created, 1)
        self.assertTrue(model.running)
        self.assertTrue(any(isinstance(agent, Car) for agent in model.agents))
        for _ in range(200):
            if not model.running:
                break
            model.step()
        self.assertFalse(model.running)
        self.assertEqual(model.cars_created, 1)
        self.assertFalse(any(isinstance(agent, Car) for agent in model.agents))

    def test_blocked_spawn_points_stop_spawning_then_existing_cars_finish(self):
        model = CityModel(5)
        Car(model, model.grid[model.spawn_points[0]], (5, 22))
        Car(model, model.grid[model.spawn_points[1]], (17, 1))
        with patch.object(Car, "step"), patch.object(Traffic_Light, "step"):
            for _ in range(model.spawn_interval):
                model.step()
        self.assertFalse(model.accepting_cars)
        self.assertEqual(model.stop_reason, "spawn_blocked")
        self.assertTrue(model.running)
        self.assertEqual(model.cars_created, 0)
        for light in model.traffic_lights:
            light.state = True
        with patch.object(Traffic_Light, "step"):
            for _ in range(200):
                if not model.running:
                    break
                model.step()
        self.assertFalse(model.running)
        self.assertEqual(model.cars_created, 0)
        self.assertFalse(any(isinstance(agent, Car) for agent in model.agents))

    def test_zero_car_limit_is_already_finished(self):
        model = CityModel(0)
        self.assertFalse(model.accepting_cars)
        self.assertFalse(model.running)
        self.assertEqual(model.stop_reason, "limit")


if __name__ == "__main__":
    unittest.main()
