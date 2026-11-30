import json
from pathlib import Path

import networkx as nx
from mesa import Model
from mesa.discrete_space import OrthogonalMooreGrid

from .agent import Car, Destination, DIRECTION_OFFSETS, Obstacle, Road, Traffic_Light

# Changing lanes or crossing a street costs more than driving straight,
# so routes only move sideways when they need to.
STRAIGHT_COST = 1
SIDEWAYS_COST = 1.5


def is_legal_move(move, from_direction, to_direction):
    """A move may not go against the direction of either cell, and may not enter
    the opposite lane. Sideways moves are legal: that is how a car changes lanes
    or crosses a street at an intersection."""
    from_x, from_y = DIRECTION_OFFSETS[from_direction]
    to_x, to_y = DIRECTION_OFFSETS[to_direction]
    if move[0] * from_x + move[1] * from_y < 0:
        return False
    if move[0] * to_x + move[1] * to_y < 0:
        return False
    return (to_x, to_y) != (-from_x, -from_y)


class CityModel(Model):
    """Mesa city model built from the course map (city_files/2025_base.txt)."""

    def __init__(self, N=0, seed=42):
        super().__init__(seed=seed)

        city_files = Path(__file__).resolve().parent.parent / "city_files"
        with (city_files / "mapDictionary.json").open(encoding="utf-8") as dictionary_file:
            data_dictionary = json.load(dictionary_file)
        map_rows = (city_files / "2025_base.txt").read_text(encoding="utf-8").splitlines()

        self.map_rows = map_rows
        self.width = len(map_rows[0])
        self.height = len(map_rows)
        if any(len(row) != self.width for row in map_rows):
            raise ValueError("Every map row must have the same width.")

        # N is the most cars the simulation will create. 0 means no limit: cars keep
        # coming every 10 steps until none can be added.
        self.num_agents = N
        self.cars_created = 0
        self.cars_arrived = 0
        self.spawn_interval = 10
        self.stop_reason = None

        # Both groups of lights share one cycle: "s" lights are green first,
        # then "S" lights, so two crossing streets are never green together.
        self.short_green = int(data_dictionary["s"])
        self.long_green = int(data_dictionary["S"])
        self.light_cycle = self.short_green + self.long_green

        self.grid = OrthogonalMooreGrid(
            [self.width, self.height], capacity=100, torus=False
        )
        self.traffic_lights = []
        self.road_directions = {}
        self.destinations = set()

        light_cells = []
        for row_index, row in enumerate(map_rows):
            for column, symbol in enumerate(row):
                if symbol not in data_dictionary:
                    raise ValueError(
                        f"Map symbol {symbol!r} at row {row_index}, "
                        f"column {column} is missing from mapDictionary.json."
                    )
                position = (column, self.height - row_index - 1)
                cell = self.grid[position]

                if symbol in ("v", "^", ">", "<"):
                    Road(self, cell, data_dictionary[symbol])
                    self.road_directions[position] = data_dictionary[symbol]
                elif symbol in ("S", "s"):
                    light = Traffic_Light(
                        self, cell, symbol == "s", int(data_dictionary[symbol])
                    )
                    self.traffic_lights.append(light)
                    light_cells.append(position)
                elif symbol == "#":
                    Obstacle(self, cell)
                elif symbol == "D":
                    Destination(self, cell)
                    self.destinations.add(position)

        for position, direction in self._infer_light_directions(light_cells).items():
            Road(self, self.grid[position], direction)
            self.road_directions[position] = direction

        # Cars start at the four corners of the map.
        self.spawn_points = [
            (0, 0),
            (0, self.height - 1),
            (self.width - 1, 0),
            (self.width - 1, self.height - 1),
        ]
        for point in self.spawn_points:
            if point not in self.road_directions:
                raise ValueError(f"Spawn point {point} must be on a road.")

        self.road_graph = self._build_road_graph()
        self.reachable_destinations = {}
        for point in self.spawn_points:
            paths = nx.single_source_shortest_path(self.road_graph, point)
            destinations = sorted(node for node in paths if node in self.destinations)
            if not destinations:
                raise ValueError(f"No destination is reachable from spawn point {point}.")
            self.reachable_destinations[point] = destinations
        self.running = True

    def _infer_light_directions(self, light_cells):
        """A light sits on a road, so it points the same way as the road cell that
        feeds it. Lights can feed other lights, so this repeats until all are known."""
        known = dict(self.road_directions)
        pending = set(light_cells)
        while pending:
            resolved = {}
            for x, y in pending:
                for direction, (dx, dy) in DIRECTION_OFFSETS.items():
                    if known.get((x - dx, y - dy)) == direction:
                        resolved[(x, y)] = direction
            if not resolved:
                raise ValueError(f"Could not infer a direction for lights at {sorted(pending)}")
            known.update(resolved)
            pending -= resolved.keys()
        return {position: known[position] for position in light_cells}

    def _build_road_graph(self):
        """Connect road cells with legal moves. A destination is entered from any road
        cell beside it and has no way out, so routes never pass through one."""
        graph = nx.DiGraph()
        for position in self.road_directions:
            graph.add_node(position, destination=False)
        for position in self.destinations:
            graph.add_node(position, destination=True)

        for (x, y), direction in self.road_directions.items():
            for move in DIRECTION_OFFSETS.values():
                target = (x + move[0], y + move[1])
                if target in self.destinations:
                    graph.add_edge((x, y), target, weight=STRAIGHT_COST)
                elif target in self.road_directions and is_legal_move(
                    move, direction, self.road_directions[target]
                ):
                    cost = STRAIGHT_COST if move == DIRECTION_OFFSETS[direction] else SIDEWAYS_COST
                    graph.add_edge((x, y), target, weight=cost)
        return graph

    def find_route(self, start, destination):
        """Return the cheapest route to a destination, or raise if none exists."""
        if destination not in self.road_graph:
            raise nx.NodeNotFound(f"Destination {destination} is not on the map.")
        if not self.road_graph.nodes[destination]["destination"]:
            raise ValueError(f"Cell {destination} is not a destination.")
        return nx.shortest_path(self.road_graph, source=start, target=destination, weight="weight")

    def step(self):
        """Advance the model by one step."""
        if not self.running:
            return

        limit_reached = self.num_agents and self.cars_created >= self.num_agents
        if self.steps % self.spawn_interval == 0 and not limit_reached:
            if self._spawn_car() == 0:
                self.running = False
                self.stop_reason = "No se pudo agregar ningún carro"
                return

        self.agents.shuffle_do("step")

        if limit_reached and not any(isinstance(agent, Car) for agent in self.agents):
            self.running = False
            self.stop_reason = "Todos los carros llegaron"

    def _spawn_car(self):
        """Add a car on every free spawn point. Return how many were added."""
        added = 0
        for point in self.spawn_points:
            if self.num_agents and self.cars_created >= self.num_agents:
                break
            cell = self.grid[point]
            if any(isinstance(agent, Car) for agent in cell.agents):
                continue
            destination = self.random.choice(self.reachable_destinations[point])
            Car(self, cell, destination)
            self.cars_created += 1
            added += 1
        return added
