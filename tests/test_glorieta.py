import unittest
from unittest.mock import patch

from traffic_base.agent import (
    Car,
    DIAGONAL_COST,
    DIAGONAL_OFFSETS,
    Monument,
    Obstacle,
    Road,
)
from traffic_base.model import CityModel

# The tower sits in the middle of the glorieta block, at file row 14, column 14
# (both counted from 0; line 15 of the file).
MONUMENT = (14, 22)
# The island's cut corners, as (x, y) -> direction of the diagonal road.
CORNERS = {
    (13, 23): "DownLeft",
    (15, 23): "UpLeft",
    (13, 21): "DownRight",
    (15, 21): "UpRight",
}


def is_diagonal(move):
    return move[0] != 0 and move[1] != 0


class GlorietaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = CityModel(100)

    def test_monument_stands_on_the_island_and_off_the_road(self):
        self.assertEqual(self.model.monuments, [MONUMENT])
        self.assertTrue(any(
            isinstance(agent, Monument) for agent in self.model.grid[MONUMENT].agents
        ))
        self.assertNotIn(MONUMENT, self.model.road_graph)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            neighbor = (MONUMENT[0] + dx, MONUMENT[1] + dy)
            self.assertTrue(any(
                isinstance(agent, Obstacle) for agent in self.model.grid[neighbor].agents
            ))

    def test_island_corners_are_diagonal_roads(self):
        for corner, direction in CORNERS.items():
            with self.subTest(corner=corner):
                self.assertEqual(
                    self.model.road_graph.nodes[corner]["directions"], {direction}
                )

    def test_diagonal_moves_only_touch_a_diagonal_road(self):
        graph = self.model.road_graph
        diagonal_edges = []
        for first, second in graph.edges:
            move = (second[0] - first[0], second[1] - first[1])
            if is_diagonal(move):
                diagonal_edges.append((first, second))
        # Without the guard every two-lane street would get diagonal lane changes.
        self.assertTrue(diagonal_edges)
        for first, second in diagonal_edges:
            self.assertTrue({first, second} & CORNERS.keys(), (first, second))

    def test_the_ring_cuts_its_corner_diagonally(self):
        graph = self.model.road_graph
        # Top lane going left, into the top-left corner, then down the left side.
        self.assertEqual(graph.edges[(14, 24), (13, 23)]["weight"], DIAGONAL_COST)
        self.assertEqual(graph.edges[(13, 23), (12, 22)]["weight"], 1)
        self.assertFalse(graph.has_edge((13, 23), (14, 24)))

    def test_cars_drive_round_the_glorieta_facing_diagonally(self):
        model = CityModel(60)
        previous = {}
        diagonal_moves = []
        for _ in range(500):
            if not model.running:
                break
            model.step()
            for agent in model.agents:
                if not isinstance(agent, Car):
                    continue
                before = previous.get(agent.unique_id)
                now = agent.cell.coordinate
                if before and is_diagonal((now[0] - before[0], now[1] - before[1])):
                    diagonal_moves.append((before, now, agent.direction))
                previous[agent.unique_id] = now
        # Cars really cut the corners, only there, and face the way they move.
        self.assertTrue(diagonal_moves)
        for before, now, direction in diagonal_moves:
            self.assertTrue({before, now} & CORNERS.keys(), (before, now))
            self.assertEqual(
                DIAGONAL_OFFSETS[direction], (now[0] - before[0], now[1] - before[1])
            )
        self.assertGreater(model.cars_arrived, 0)

    def test_a_crossing_touching_a_diagonal_road_only_at_a_corner_is_rejected(self):
        model = CityModel(100)
        crossing_cells = set(model.intersections_by_cell)

        def straight_neighbors(cell):
            return {(cell[0] + dx, cell[1] + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))}

        # A cell that meets a crossing only diagonally, never side by side with it,
        # so a check of the four straight neighbors alone would miss it.
        corner_only = next(
            (x + dx, y + dy)
            for x, y in sorted(crossing_cells)
            for dx, dy in DIAGONAL_OFFSETS.values()
            if 0 <= x + dx < model.width and 0 <= y + dy < model.height
            and (x + dx, y + dy) not in crossing_cells
            and not straight_neighbors((x + dx, y + dy)) & crossing_cells
        )
        Road(model, model.grid[corner_only], "UpLeft")
        with self.assertRaisesRegex(ValueError, "touches the diagonal road"):
            model._reject_crossings_next_to_diagonals()

    def test_building_the_model_runs_the_crossing_check(self):
        with patch.object(
            CityModel, "_reject_crossings_next_to_diagonals", side_effect=ValueError("checked")
        ):
            with self.assertRaisesRegex(ValueError, "checked"):
                CityModel(100)


if __name__ == "__main__":
    unittest.main()
