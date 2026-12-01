import json
from pathlib import Path

import networkx as nx
from mesa import Model
from mesa.discrete_space import OrthogonalMooreGrid

from .agent import (
    Car,
    Destination,
    DIRECTION_OFFSETS,
    Obstacle,
    Road,
    SIDEWAYS_COST,
    STRAIGHT_COST,
    Traffic_Light,
    is_legal_move,
)


class CityModel(Model):
    """Create the Mesa city model from the cyberpunk character map."""

    GREEN_STEPS = 8
    ALL_RED_STEPS = 2

    def __init__(self, N, seed=42):
        super().__init__(seed=seed)

        city_files = Path(__file__).resolve().parent.parent / "city_files"
        dictionary_path = city_files / "mapDictionary.json"
        map_path = city_files / "2026_cyberpunk.txt"
        intersections_path = city_files / "intersections.json"
        signal_groups_path = city_files / "traffic_light_groups.json"

        with dictionary_path.open(encoding="utf-8") as dictionary_file:
            data_dictionary = json.load(dictionary_file)

        map_rows = map_path.read_text(encoding="utf-8").splitlines()
        if not map_rows or not map_rows[0]:
            raise ValueError(f"Map is empty: {map_path}")

        self.map_rows = map_rows
        self.width = len(map_rows[0])
        self.height = len(map_rows)
        if any(len(row) != self.width for row in map_rows):
            raise ValueError("Every map row must have the same width.")
        special_roads = self._infer_special_roads(map_rows, data_dictionary)

        self.num_agents = N
        self.cars_created = 0
        self.cars_arrived = 0
        self.completed_trip_steps = 0
        self.traffic_wait_steps = 0
        self.signal_wait_steps = 0
        self.intersection_wait_steps = 0
        self.accepting_cars = True
        self.stop_reason = None
        self.spawn_interval = 10
        self._next_spawn_point = 0
        self._last_destination = None
        self.traffic_lights = []
        self.grid = OrthogonalMooreGrid(
            [self.width, self.height], capacity=100, torus=False
        )

        for row_index, row in enumerate(map_rows):
            for column, symbol in enumerate(row):
                if symbol not in data_dictionary:
                    raise ValueError(
                        f"Map symbol {symbol!r} at row {row_index}, "
                        f"column {column} is missing from mapDictionary.json."
                    )

                cell = self.grid[(column, self.height - row_index - 1)]

                if symbol in ("v", "^", ">", "<"):
                    Road(self, cell, data_dictionary[symbol])
                elif symbol in ("S", "s"):
                    traffic_light = Traffic_Light(
                        self,
                        cell,
                        False if symbol == "S" else True,
                        int(data_dictionary[symbol]),
                    )
                    self.traffic_lights.append(traffic_light)
                    for direction in special_roads[(row_index, column)]:
                        Road(self, cell, direction)
                elif symbol == "#":
                    Obstacle(self, cell)
                elif symbol == "D":
                    Destination(self, cell)
                else:
                    raise ValueError(
                        f"Unsupported map symbol {symbol!r} at row "
                        f"{row_index}, column {column}."
                    )

        with intersections_path.open(encoding="utf-8") as intersections_file:
            intersections = json.load(intersections_file)
        for intersection in intersections:
            x = intersection["x"]
            y = intersection["y"]
            direction = intersection["direction"]
            if (
                not isinstance(x, int)
                or isinstance(x, bool)
                or not isinstance(y, int)
                or isinstance(y, bool)
                or not 0 <= x < self.width
                or not 0 <= y < self.height
                or direction not in DIRECTION_OFFSETS
            ):
                raise ValueError(f"Invalid intersection: {intersection!r}")

            cell = self.grid[(x, y)]
            roads = [agent for agent in cell.agents if isinstance(agent, Road)]
            if not roads or any(isinstance(agent, Obstacle) for agent in cell.agents):
                raise ValueError(f"Intersection {(x, y)} must be on a road.")
            if not any(road.direction == direction for road in roads):
                Road(self, cell, direction)

        intersection_cells = {(item["x"], item["y"]) for item in intersections}
        self.intersections_by_cell = {}
        for x, y in intersection_cells:
            crossing = frozenset(((x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)))
            if crossing <= intersection_cells:
                for point in crossing:
                    if point in self.intersections_by_cell:
                        raise ValueError(f"Overlapping intersections at {point}.")
                    self.intersections_by_cell[point] = crossing

        self.spawn_points = [(3, 30)]
        for point in self.spawn_points:
            if not any(isinstance(agent, Road) for agent in self.grid[point].agents):
                raise ValueError(f"Spawn point {point} must be on a road.")

        self.road_graph = self._build_road_graph()
        with signal_groups_path.open(encoding="utf-8") as groups_file:
            signal_groups = json.load(groups_file)
        self.signal_groups = []
        for group in signal_groups:
            lights = {"horizontal": [], "vertical": []}
            for axis, directions in (
                ("horizontal", {"Left", "Right"}),
                ("vertical", {"Up", "Down"}),
            ):
                for position in group[axis]:
                    point = tuple(position)
                    if point not in self.road_graph:
                        raise ValueError(f"Signal {point} must be on a road.")
                    predecessors = list(self.road_graph.predecessors(point))
                    if len(predecessors) != 1:
                        raise ValueError(f"Signal {point} must have one approach.")
                    previous = predecessors[0]
                    offset = (point[0] - previous[0], point[1] - previous[1])
                    direction = next(
                        name for name, delta in DIRECTION_OFFSETS.items() if delta == offset
                    )
                    cell = self.grid[point]
                    if direction not in directions or any(
                        isinstance(agent, Traffic_Light) for agent in cell.agents
                    ):
                        raise ValueError(f"Invalid {axis} signal at {point}.")
                    light = Traffic_Light(
                        self, cell, state=axis == "horizontal", coordinated=True
                    )
                    lights[axis].append(light)
                    self.traffic_lights.append(light)
            self.signal_groups.append(lights)

        self.reachable_destinations = {}
        for point in self.spawn_points:
            paths = nx.single_source_shortest_path(self.road_graph, point)
            destinations = sorted(
                node for node in paths
                if node != point and self.road_graph.nodes[node]["destination"]
            )
            if not destinations:
                raise ValueError(f"No destination is reachable from spawn point {point}.")
            self.reachable_destinations[point] = destinations
        self.running = self.accepting_cars

    def _build_road_graph(self):
        """Connect legal forward and sideways moves between neighboring road cells."""
        graph = nx.DiGraph()

        for cell in self.grid.all_cells.cells:
            roads = [agent for agent in cell.agents if isinstance(agent, Road)]
            if not roads:
                continue
            graph.add_node(
                cell.coordinate,
                directions={road.direction for road in roads},
                destination=any(
                    isinstance(agent, Destination) for agent in cell.agents
                ),
            )

        for point, data in graph.nodes(data=True):
            for move in DIRECTION_OFFSETS.values():
                neighbor = (point[0] + move[0], point[1] + move[1])
                if neighbor not in graph:
                    continue
                legal_pairs = [
                    (from_direction, to_direction)
                    for from_direction in data["directions"]
                    for to_direction in graph.nodes[neighbor]["directions"]
                    if is_legal_move(move, from_direction, to_direction)
                ]
                if legal_pairs:
                    cost = min(
                        STRAIGHT_COST
                        if move == DIRECTION_OFFSETS[from_direction]
                        else SIDEWAYS_COST
                        for from_direction, _ in legal_pairs
                    )
                    graph.add_edge(point, neighbor, weight=cost)

        destination_cells = {
            cell.coordinate
            for cell in self.grid.all_cells.cells
            if any(isinstance(agent, Destination) for agent in cell.agents)
        }
        destination_approaches = {
            (x + dx, y + dy)
            for x, y in destination_cells
            for dx, dy in DIRECTION_OFFSETS.values()
            if (x + dx, y + dy) in graph
        }
        for point in graph:
            graph.nodes[point]["destination"] = point in destination_approaches

        return graph

    def find_route(self, start, destination, avoid=None):
        """Return the shortest route, optionally avoiding occupied road cells."""
        if destination not in self.road_graph:
            raise nx.NodeNotFound(f"Destination {destination} is not a road cell.")
        if not self.road_graph.nodes[destination]["destination"]:
            raise ValueError(f"Cell {destination} is not a destination.")
        if avoid and destination in avoid:
            raise nx.NetworkXNoPath(f"Destination {destination} is occupied.")
        graph = self.road_graph
        if avoid:
            graph = graph.copy()
            graph.remove_nodes_from(set(avoid) - {start})
        return nx.shortest_path(graph, source=start, target=destination, weight="weight")

    def exit_reserved(self, position, exclude=None):
        for car in self.agents:
            if not isinstance(car, Car) or car is exclude:
                continue
            crossing = self.intersections_by_cell.get(car.cell.coordinate)
            if crossing is None:
                continue
            for point in car.route[car.route_index + 1:]:
                if point not in crossing:
                    if point == position:
                        return True
                    break
        return False

    @staticmethod
    def _infer_special_roads(map_rows, data_dictionary):
        """Find road directions hidden under traffic lights."""
        arrows = {symbol: data_dictionary[symbol] for symbol in ("v", "^", ">", "<")}
        special_cells = {
            (row_index, column)
            for row_index, row in enumerate(map_rows)
            for column, symbol in enumerate(row)
            if symbol in ("S", "s")
        }
        directions = {point: set() for point in special_cells}
        height, width = len(map_rows), len(map_rows[0])

        for row, column in special_cells:
            for neighbor_row, neighbor_column in (
                (row - 1, column),
                (row + 1, column),
                (row, column - 1),
                (row, column + 1),
            ):
                if 0 <= neighbor_row < height and 0 <= neighbor_column < width:
                    symbol = map_rows[neighbor_row][neighbor_column]
                    if symbol in arrows:
                        directions[(row, column)].add(arrows[symbol])

        unresolved = [point for point, roads in directions.items() if not roads]
        if unresolved:
            raise ValueError(
                f"Could not infer road directions for map cells: {unresolved}"
            )
        return directions

    def step(self):
        """Advance the model by one step."""
        if not self.running:
            return
        phase = self.steps % (2 * (self.GREEN_STEPS + self.ALL_RED_STEPS))
        horizontal_green = phase < self.GREEN_STEPS
        vertical_green = (
            self.GREEN_STEPS + self.ALL_RED_STEPS
            <= phase < 2 * self.GREEN_STEPS + self.ALL_RED_STEPS
        )
        for group in self.signal_groups:
            for light in group["horizontal"]:
                light.state = horizontal_green
            for light in group["vertical"]:
                light.state = vertical_green

        if self.accepting_cars and self.steps % self.spawn_interval == 0:
            if not self._spawn_car():
                self.accepting_cars = False
                self.stop_reason = "spawn_blocked"
            elif self.num_agents and self.cars_created >= self.num_agents:
                self.accepting_cars = False
                self.stop_reason = "limit"

        self.agents.shuffle_do("step")
        if not self.accepting_cars and not any(
            isinstance(agent, Car) for agent in self.agents
        ):
            self.running = False

    def _spawn_car(self):
        for offset in range(len(self.spawn_points)):
            point_index = (self._next_spawn_point + offset) % len(
                self.spawn_points
            )
            point = self.spawn_points[point_index]
            cell = self.grid[point]

            if (
                any(isinstance(agent, Car) for agent in cell.agents)
                or self.exit_reserved(point)
            ):
                continue

            candidates = [
                destination for destination in self.reachable_destinations[point]
                if destination != self._last_destination
            ]
            if not candidates:
                raise ValueError(f"No hay un destino diferente alcanzable desde {point}.")
            destination = self.random.choice(candidates)
            Car(self, cell, destination)
            self._last_destination = destination
            self.cars_created += 1
            self._next_spawn_point = (point_index + 1) % len(self.spawn_points)
            return True
        return False
