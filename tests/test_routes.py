import unittest
from unittest.mock import patch

import networkx as nx

from traffic_base.agent import (
    Car,
    DIAGONAL_COST,
    DIAGONAL_OFFSETS,
    Destination,
    MOVE_OFFSETS,
    Road,
    SIDEWAYS_COST,
    STRAIGHT_COST,
    is_legal_move,
)
from traffic_base.model import CityModel


class RouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = CityModel(100)

    def test_official_map_dimensions_and_corner_spawns(self):
        self.assertEqual((self.model.width, self.model.height),         (36, 37))
        self.assertEqual(
            self.model.spawn_points,
                    [(0, 0), (0, 36), (35, 0), (35, 36)],
        )
        for point in self.model.spawn_points:
            with self.subTest(point=point):
                self.assertEqual(self.model.grid[point].coordinate, point)
                self.assertTrue(any(
                    isinstance(agent, Road) for agent in self.model.grid[point].agents
                ))
        self.assertEqual(self.model.map_rows[14][14], "A")

    def test_road_edges_follow_both_directions_and_allow_legal_lane_changes(self):
        graph = self.model.road_graph
        self.assertTrue(graph.has_edge((3, 32), (4, 32)))
        self.assertFalse(graph.has_edge((4, 32), (3, 32)))

        for first, second, data in graph.edges(data=True):
            move = (second[0] - first[0], second[1] - first[1])
            legal_pairs = [
                (from_direction, to_direction)
                for from_direction in graph.nodes[first]["directions"]
                for to_direction in graph.nodes[second]["directions"]
                if is_legal_move(move, from_direction, to_direction)
            ]
            self.assertTrue(legal_pairs, (first, second))
            expected_cost = min(
                STRAIGHT_COST
                if move == MOVE_OFFSETS[from_direction]
                else DIAGONAL_COST if move in DIAGONAL_OFFSETS.values() else SIDEWAYS_COST
                for from_direction, _ in legal_pairs
            )
            self.assertEqual(data["weight"], expected_cost)

        route = self.model.find_route((3, 32), (7, 25))
        self.assertTrue(any(
            graph.edges[first, second]["weight"] == SIDEWAYS_COST
            for first, second in zip(route, route[1:])
        ))

    def test_destinations_are_reached_from_adjacent_street_cells(self):
        destination_cells = {
            cell.coordinate
            for cell in self.model.grid.all_cells.cells
            if any(isinstance(agent, Destination) for agent in cell.agents)
        }
        for start in self.model.spawn_points:
            targets = self.model.reachable_destinations[start]
            self.assertGreater(len(targets), 4)
            for target in targets:
                with self.subTest(start=start, target=target):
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

        self.assertFalse(destination_cells & set(self.model.road_graph))

    def test_routes_use_inner_streets(self):
        total_routes = 0
        routes_through_center = 0
        for start in self.model.spawn_points:
            for target in self.model.reachable_destinations[start]:
                total_routes += 1
                route = self.model.find_route(start, target)
                routes_through_center += any(
                    12 <= x < 25 and 12 <= y < 25 for x, y in route
                )
        self.assertGreaterEqual(routes_through_center, total_routes // 3)

    def test_crossing_overlays_match_the_map(self):
        self.assertEqual(len(set(self.model.intersections_by_cell.values())), 7)
        for point, crossing in self.model.intersections_by_cell.items():
            with self.subTest(point=point):
                self.assertEqual(len(crossing), 4)
                self.assertIn(point, self.model.road_graph)
                self.assertNotEqual(
                    self.model.map_rows[self.model.height - point[1] - 1][point[0]],
                    "#",
                )

    def test_traffic_light_phase_has_green_and_clearance_periods(self):
        model = CityModel(1)
        crossing = model.traffic_light_groups[0]

        for step, expected in (
            (0, "north_south"),
            (9, "north_south"),
            (10, "all_red"),
            (11, "east_west"),
            (20, "east_west"),
            (21, "all_red"),
            (22, "north_south"),
        ):
            with self.subTest(step=step):
                model.steps = step
                self.assertEqual(model.traffic_light_phase(crossing), expected)

    def test_single_axis_crossings_only_show_the_legal_green(self):
        model = CityModel(1)
        single_axis_crossings = [
            crossing
            for crossing, axes in model.traffic_light_axes.items()
            if len(axes) == 1
        ]
        self.assertTrue(single_axis_crossings)

        for crossing in single_axis_crossings:
            for step in (0, 10, 11, 21, 22):
                with self.subTest(crossing=min(crossing), step=step):
                    model.steps = step
                    self.assertEqual(
                        model.traffic_light_phase(crossing),
                        model.traffic_light_axes[crossing][0],
                    )

    def test_car_waits_for_green_before_entering_a_crossing(self):
        model = CityModel(100)
        crossing = model.traffic_light_groups[0]
        source, entry = next(
            (source, target)
            for source, target in model.road_graph.edges
            if target in crossing
            and source not in crossing
            and source[0] != target[0]
        )
        destination = next(
            node
            for node, data in model.road_graph.nodes(data=True)
            if data["destination"]
            and node != entry
            and nx.has_path(model.road_graph, entry, node)
        )
        car = Car(model, model.grid[source], destination)
        car.route = [source, *model.find_route(entry, destination)]
        model.steps = 0

        car.step()
        self.assertEqual(car.cell.coordinate, source)
        self.assertEqual(model.signal_wait_steps, 1)

        model.steps = 11
        car.step()
        self.assertEqual(car.cell.coordinate, entry)
        self.assertEqual(model.signal_wait_steps, 1)

    def test_original_signal_markers_are_ordinary_road_cells(self):
        marked_cells = [
            (row_index, column)
            for row_index, row in enumerate(self.model.map_rows)
            for column, symbol in enumerate(row)
            if symbol in ("S", "s")
        ]
        self.assertEqual(len(marked_cells), 48)

        for row, column in marked_cells:
            point = (column, self.model.height - row - 1)
            roads = [
                agent for agent in self.model.grid[point].agents
                if isinstance(agent, Road)
            ]
            self.assertTrue(roads, point)
            self.assertEqual(
                {road.direction for road in roads},
                self.model.road_graph.nodes[point]["directions"],
            )

    def test_spawns_one_car_at_each_free_corner(self):
        model = CityModel(5)

        self.assertEqual(model._spawn_car(), 4)
        cars = [agent for agent in model.agents if isinstance(agent, Car)]
        self.assertEqual({car.cell.coordinate for car in cars}, set(model.spawn_points))
        self.assertEqual(model._spawn_car(), 0)

        blocked_corner = model.spawn_points[1]
        blocker = next(car for car in cars if car.cell.coordinate == blocked_corner)
        blocker.remove()
        self.assertEqual(model._spawn_car(), 1)
        replacement = next(
            car for car in model.agents
            if isinstance(car, Car) and car.cell.coordinate == blocked_corner
        )
        self.assertEqual(replacement.cell.coordinate, blocked_corner)
        x, y = blocked_corner
        self.assertEqual(model.heatmap[model.height - y - 1][x], 2)

    def test_duration_stops_spawning_and_allows_cars_to_finish(self):
        model = CityModel(2, spawn_interval=1)
        self.assertTrue(model.running)
        self.assertTrue(model.accepting_cars)
        self.assertIsNone(model.stop_reason)

        model.step()
        self.assertEqual(model.cars_created, 4)
        self.assertTrue(model.accepting_cars)
        model.step()
        created_at_end = model.cars_created
        self.assertGreater(created_at_end, 4)
        self.assertFalse(model.accepting_cars)
        self.assertEqual(model.stop_reason, "duration")
        self.assertTrue(model.running)

        for _ in range(1000):
            if not model.running:
                break
            model.step()
        self.assertFalse(model.running)
        self.assertEqual(model.cars_created, created_at_end)
        self.assertEqual(model.cars_arrived, created_at_end)

    def test_duration_shorter_than_interval_stops_without_spawns(self):
        model = CityModel(2, spawn_interval=10)
        model.step()
        self.assertTrue(model.running)
        model.step()
        self.assertFalse(model.running)
        self.assertEqual(model.stop_reason, "duration")
        self.assertEqual(model.cars_created, 0)

    def test_temporary_spawn_block_retries_after_cars_move(self):
        model = CityModel(100, spawn_interval=1)
        for point in model.spawn_points:
            destination = model.reachable_destinations[point][0]
            Car(model, model.grid[point], destination)

        model.step()
        self.assertTrue(model.accepting_cars)
        self.assertIsNone(model.stop_reason)

        model.step()
        self.assertGreater(model.cars_created, 0)

    def test_multiple_cars_complete_their_trips(self):
        model = CityModel(20)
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

    def test_heatmap_counts_entries_not_waiting_and_keeps_arrival(self):
        model = CityModel(10)
        start = model.spawn_points[0]
        destination = model.reachable_destinations[start][0]
        car = Car(model, model.grid[start], destination)
        route = car.route[:]
        start_row = model.height - start[1] - 1
        self.assertEqual(model.heatmap[start_row][start[0]], 1)

        with patch.object(car, "_movement_block", return_value="traffic"):
            car.step()
        self.assertEqual(sum(map(sum, model.heatmap)), 1)

        for _ in range(len(route) - 1):
            car.step()
        self.assertEqual(model.cars_arrived, 1)
        for x, y in route:
            self.assertEqual(model.heatmap[model.height - y - 1][x], 1)
        self.assertEqual(sum(map(sum, model.heatmap)), len(route))

    def test_invalid_destinations_are_explicit(self):
        with self.assertRaises(ValueError):
            self.model.find_route((3, 32), (4, 32))
        with self.assertRaises(nx.NodeNotFound):
            self.model.find_route((3, 32), (100, 100))


if __name__ == "__main__":
    unittest.main()
