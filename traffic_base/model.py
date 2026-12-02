import json
from pathlib import Path

import networkx as nx
from mesa import Model
from mesa.discrete_space import OrthogonalMooreGrid

from .agent import (
    Car,
    Taxi,
    DIAGONAL_COST,
    DIAGONAL_OFFSETS,
    Destination,
    DIRECTION_OFFSETS,
    MOVE_OFFSETS,
    Monument,
    Obstacle,
    Road,
    SIDEWAYS_COST,
    STRAIGHT_COST,
    is_legal_move,
)

from .ambulance import Ambulance

# Duración de las fases de los semáforos en pasos de Mesa.
TRAFFIC_LIGHT_GREEN_STEPS = 10
TRAFFIC_LIGHT_CLEARANCE_STEPS = 1
TRAFFIC_LIGHT_CYCLE_STEPS = 2 * (
    TRAFFIC_LIGHT_GREEN_STEPS + TRAFFIC_LIGHT_CLEARANCE_STEPS
)


def move_cost(move, from_direction):
    if move == MOVE_OFFSETS[from_direction]:
        return STRAIGHT_COST
    if move in DIAGONAL_OFFSETS.values():
        return DIAGONAL_COST
    return SIDEWAYS_COST


class CityModel(Model):
    """Create the Mesa city model from the cyberpunk character map."""

    def __init__(self, duration_steps=100, seed=42, spawn_interval=10):
        super().__init__(seed=seed)
        if (
            isinstance(duration_steps, bool)
            or not isinstance(duration_steps, int)
            or duration_steps < 1
        ):
            raise ValueError("duration_steps must be a positive integer.")
        if (
            isinstance(spawn_interval, bool)
            or not isinstance(spawn_interval, int)
            or spawn_interval < 1
        ):
            raise ValueError("spawn_interval must be a positive integer.")

        # Cargar el mapa oficial, el diccionario y las coordenadas de cruces.
        city_files = Path(__file__).resolve().parent.parent / "city_files"
        dictionary_path = city_files / "mapDictionary.json"
        map_path = city_files / "2026_cyberpunk.txt"
        intersections_path = city_files / "intersections.json"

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

        # La duración limita la generación, no la cantidad total de carros.
        self.duration_steps = duration_steps
        # Mapa de calor: guardar en memoria las visitas de cada celda.
        self.heatmap = [[0] * self.width for _ in range(self.height)]
        self.cars_created = 0
        self.cars_arrived = 0
        self.completed_trip_steps = 0
        self.traffic_wait_steps = 0
        self.intersection_wait_steps = 0
        self.signal_wait_steps = 0
        self.accepting_cars = True
        self.stop_reason = None
        self.spawn_interval = spawn_interval
        self._last_destination = None
        self.monuments = []
        self.grid = OrthogonalMooreGrid(
            [self.width, self.height], capacity=100, torus=False
        )

        # Crear calles, obstáculos y destinos a partir de los símbolos del mapa.
        for row_index, row in enumerate(map_rows):
            for column, symbol in enumerate(row):
                if symbol not in data_dictionary:
                    raise ValueError(
                        f"Map symbol {symbol!r} at row {row_index}, "
                        f"column {column} is missing from mapDictionary.json."
                    )

                cell = self.grid[(column, self.height - row_index - 1)]

                if symbol in ("v", "^", ">", "<", "7", "9", "1", "3"):
                    Road(self, cell, data_dictionary[symbol])
                elif symbol in ("S", "s"):
                    for direction in special_roads[(row_index, column)]:
                        Road(self, cell, direction)
                elif symbol == "#":
                    Obstacle(self, cell)
                elif symbol == "D":
                    Destination(self, cell)
                elif symbol == "A":
                    Monument(self, cell)
                    self.monuments.append(cell.coordinate)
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

        # Agrupar las coordenadas elegidas en cruces de cuatro celdas.
        intersection_cells = {(item["x"], item["y"]) for item in intersections}
        self.intersections_by_cell = {}
        for x, y in intersection_cells:
            crossing = frozenset(((x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)))
            if crossing <= intersection_cells:
                for point in crossing:
                    if point in self.intersections_by_cell:
                        raise ValueError(f"Overlapping intersections at {point}.")
                    self.intersections_by_cell[point] = crossing

        self._reject_crossings_next_to_diagonals()
        self.traffic_light_groups = sorted(
            set(self.intersections_by_cell.values()), key=min
        )

        # Puntos de generación en las cuatro esquinas.
        self.spawn_points = [
            (0, 0),
            (0, self.height - 1),
            (self.width - 1, 0),
            (self.width - 1, self.height - 1),
        ]
        for point in self.spawn_points:
            if not any(isinstance(agent, Road) for agent in self.grid[point].agents):
                raise ValueError(f"Spawn point {point} must be on a road.")

        # Detectar qué ejes tienen entradas legales para cada semáforo.
        self.road_graph = self._build_road_graph()
        self.traffic_light_axes = {}
        self.traffic_light_offsets = {}
        dual_axis_index = 0
        for crossing in self.traffic_light_groups:
            axes = {
                "east_west" if source[0] != target[0] else "north_south"
                for source, target in self.road_graph.edges
                if target in crossing and source not in crossing
            }
            if not axes:
                raise ValueError(f"Intersection {min(crossing)} has no legal entrances.")
            self.traffic_light_axes[crossing] = tuple(
                axis for axis in ("north_south", "east_west") if axis in axes
            )
            self.traffic_light_offsets[crossing] = dual_axis_index * 3
            if len(axes) > 1:
                dual_axis_index += 1

        # Guardar los destinos alcanzables desde cada esquina.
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
        self.taxi_dropoffs = {}
        approaches = nx.get_node_attributes(self.road_graph, "destination_markers")
        for pickup in approaches:
            reachable = nx.descendants(self.road_graph, pickup)
            self.taxi_dropoffs[pickup] = sorted(
                dropoff for dropoff, markers in approaches.items()
                if dropoff in reachable and approaches[pickup].isdisjoint(markers)
            )
        self.ambulance = Ambulance.for_city(self)
        self.running = self.accepting_cars

    def _build_road_graph(self):
        """Connect legal forward and sideways moves between neighboring road cells."""
        # Construir el grafo dirigido y asignar costos a cada movimiento legal.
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
            for move in MOVE_OFFSETS.values():
                neighbor = (point[0] + move[0], point[1] + move[1])
                if neighbor not in graph:
                    continue
                # La glorieta usa diagonales solo en las esquinas de la isla.
                if move in DIAGONAL_OFFSETS.values() and not (
                    (data["directions"] | graph.nodes[neighbor]["directions"])
                    & DIAGONAL_OFFSETS.keys()
                ):
                    continue
                legal_pairs = [
                    (from_direction, to_direction)
                    for from_direction in data["directions"]
                    for to_direction in graph.nodes[neighbor]["directions"]
                    if is_legal_move(move, from_direction, to_direction)
                ]
                if legal_pairs:
                    cost = min(move_cost(move, from_direction) for from_direction, _ in legal_pairs)
                    graph.add_edge(point, neighbor, weight=cost)

        # Los carros llegan a una calle adyacente a una D del mapa.
        destination_cells = {
            cell.coordinate
            for cell in self.grid.all_cells.cells
            if any(isinstance(agent, Destination) for agent in cell.agents)
        }
        for x, y in destination_cells:
            for dx, dy in DIRECTION_OFFSETS.values():
                point = (x + dx, y + dy)
                if point in graph:
                    graph.nodes[point].setdefault("destination_markers", set()).add((x, y))
        for point in graph:
            graph.nodes[point]["destination"] = "destination_markers" in graph.nodes[point]

        return graph

    def find_route(self, start, destination, avoid=None):
        """Return the shortest route, optionally avoiding occupied road cells."""
        # NetworkX calcula la ruta de menor costo; puede evitar celdas ocupadas.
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

    def traffic_light_phase(self, crossing):
        # Alternar ejes verdes y todo-rojo; un solo eje permanece en verde.
        axes = self.traffic_light_axes[crossing]
        if len(axes) == 1:
            return axes[0]

        phase_step = (
            self.steps + self.traffic_light_offsets[crossing]
        ) % TRAFFIC_LIGHT_CYCLE_STEPS
        if phase_step < TRAFFIC_LIGHT_GREEN_STEPS:
            return "north_south"
        phase_step -= TRAFFIC_LIGHT_GREEN_STEPS
        if phase_step < TRAFFIC_LIGHT_CLEARANCE_STEPS:
            return "all_red"
        phase_step -= TRAFFIC_LIGHT_CLEARANCE_STEPS
        if phase_step < TRAFFIC_LIGHT_GREEN_STEPS:
            return "east_west"
        return "all_red"

    def signal_allows_move(self, current, next_position):
        # El semáforo controla la entrada, no impide salir de un cruce.
        crossing = self.intersections_by_cell.get(next_position)
        if crossing is None or current in crossing:
            return True

        phase = self.traffic_light_phase(crossing)
        if phase == "all_red":
            return False
        axis = "east_west" if current[0] != next_position[0] else "north_south"
        return phase == axis

    def exit_reserved(self, position, exclude=None):
        # Reservar la salida para un carro que ya está dentro del cruce.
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

    def _reject_crossings_next_to_diagonals(self):
        # Los semáforos requieren entradas rectas, no diagonales.
        diagonal_roads = {
            cell.coordinate
            for cell in self.grid.all_cells.cells
            if any(
                isinstance(agent, Road) and agent.direction in DIAGONAL_OFFSETS
                for agent in cell.agents
            )
        }
        for x, y in self.intersections_by_cell:
            for dx, dy in MOVE_OFFSETS.values():
                if (x + dx, y + dy) in diagonal_roads:
                    raise ValueError(
                        f"Crossing cell {(x, y)} touches the diagonal road "
                        f"{(x + dx, y + dy)}."
                    )

    def record_visit(self, position):
        # Mapa de calor: sumar una visita y ajustar la coordenada al orden del mapa.
        x, y = position
        self.heatmap[self.height - y - 1][x] += 1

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
        # Intentar generar carros en el intervalo y avanzar los agentes.
        if not self.running:
            return
        if self.accepting_cars and self.steps % self.spawn_interval == 0:
            spawned = self._spawn_car()
            if not spawned and not any(
                isinstance(agent, Car) for agent in self.agents
            ):
                self.accepting_cars = False
                self.stop_reason = "spawn_blocked"

        if self.accepting_cars and self.steps >= self.duration_steps:
            self.accepting_cars = False
            self.stop_reason = "duration"

        self.agents.shuffle_do("step")
        ambulance_busy = self.ambulance is not None and self.ambulance.state != "idle"
        if not self.accepting_cars and not ambulance_busy and not any(
            isinstance(agent, Car) for agent in self.agents
        ):
            self.running = False

    def _spawn_car(self):
        # Generar en esquinas libres y elegir un destino alcanzable al azar.
        added = 0
        taxi_spawned = False
        for point in self.spawn_points:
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
            dropoffs = self.taxi_dropoffs[destination]
            if not taxi_spawned and dropoffs:
                Taxi(self, cell, destination, self.random.choice(dropoffs))
                taxi_spawned = True
            else:
                Car(self, cell, destination)
            self._last_destination = destination
            self.cars_created += 1
            added += 1
        return added
