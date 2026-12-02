import networkx as nx
from mesa.discrete_space import CellAgent, FixedAgent


DIRECTION_OFFSETS = {
    "Right": (1, 0),
    "Left": (-1, 0),
    "Up": (0, 1),
    "Down": (0, -1),
}
DIAGONAL_OFFSETS = {
    "UpLeft": (-1, 1),
    "UpRight": (1, 1),
    "DownLeft": (-1, -1),
    "DownRight": (1, -1),
}
MOVE_OFFSETS = {**DIRECTION_OFFSETS, **DIAGONAL_OFFSETS}

# Costos usados para preferir avanzar recto frente a un cambio lateral.
STRAIGHT_COST = 1
DIAGONAL_COST = 2 ** 0.5
SIDEWAYS_COST = 1.5


def is_legal_move(move, from_direction, to_direction):
    """Reject moves against either road direction or into the opposite lane."""
    # Comprobar que el movimiento respete los sentidos de las calles.
    from_x, from_y = MOVE_OFFSETS[from_direction]
    to_x, to_y = MOVE_OFFSETS[to_direction]
    if move[0] * from_x + move[1] * from_y < 0:
        return False
    if move[0] * to_x + move[1] * to_y < 0:
        return False
    return (to_x, to_y) != (-from_x, -from_y)


class Car(CellAgent):
    """Vehicle that follows a route to its assigned destination."""

    kind = "car"

    # Intentar otra ruta después de tres pasos bloqueado por tráfico.
    REROUTE_AFTER = 3

    def __init__(self, model, cell, destination):
        route = model.find_route(cell.coordinate, destination)
        if len(route) < 2:
            raise ValueError("A car must start away from its destination.")
        super().__init__(model)
        self.cell = cell
        self.destination = destination
        self.route = route
        self.route_index = 0
        self.blocked_steps = 0
        self.trip_steps = 0
        dx = route[1][0] - route[0][0]
        dy = route[1][1] - route[0][1]
        self.direction = next(
            direction for direction, offset in MOVE_OFFSETS.items()
            if offset == (dx, dy)
        )
        # Mapa de calor: contar la celda donde aparece el carro.
        self.model.record_visit(cell.coordinate)

    def step(self):
        # Decidir si el carro espera, busca otra ruta o avanza.
        self.trip_steps += 1
        next_position = self.route[self.route_index + 1]
        blocked = self._movement_block(next_position)
        if blocked == "signal":
            self.model.signal_wait_steps += 1
            self.blocked_steps = 0
            return
        if blocked == "traffic":
            self.blocked_steps += 1
            if self.blocked_steps < self.REROUTE_AFTER:
                self._record_wait()
                return
            self.blocked_steps = 0
            if not self._reroute():
                self._record_wait()
                return
            next_position = self.route[1]
            blocked = self._movement_block(next_position)
        if blocked:
            self._record_wait()
            self.blocked_steps = 0
            return

        self.blocked_steps = 0
        x, y = self.cell.coordinate
        offset = (next_position[0] - x, next_position[1] - y)
        self.direction = next(
            direction for direction, movement in MOVE_OFFSETS.items()
            if movement == offset
        )
        self.cell = self.model.grid[next_position]
        self.route_index += 1
        # Mapa de calor: contar la celda recorrida al avanzar, no al esperar.
        self.model.record_visit(next_position)
        # Retirar el carro al llegar y registrar la duración del viaje.
        if next_position == self.destination:
            self._arrive()

    def _arrive(self):
        self.model.cars_arrived += 1
        self.model.completed_trip_steps += self.trip_steps
        self.remove()

    def _record_wait(self):
        self.model.traffic_wait_steps += 1
        if self.cell.coordinate in self.model.intersections_by_cell:
            self.model.intersection_wait_steps += 1

    def _movement_block(self, next_position):
        # Revisar semáforos, ocupación del cruce y espacio hasta la salida.
        crossing = self.model.intersections_by_cell.get(next_position)
        entering = crossing is not None and self.cell.coordinate not in crossing
        points = [next_position]
        if entering:
            if not self.model.signal_allows_move(
                self.cell.coordinate, next_position
            ):
                return "signal"
            if any(
                isinstance(agent, Car) and agent is not self
                for point in crossing for agent in self.model.grid[point].agents
            ):
                return "traffic"
            points = []
            for point in self.route[self.route_index + 1:]:
                points.append(point)
                if point not in crossing:
                    break

        for point in points:
            agents = self.model.grid[point].agents
            if (
                any(isinstance(agent, Car) and agent is not self for agent in agents)
                or self.model.exit_reserved(point, exclude=self)
                or (self.model.ambulance is not None and point == self.model.ambulance.landing)
            ):
                return "traffic"
        return None

    def _reroute(self):
        # Buscar una ruta alternativa que evite las celdas ocupadas.
        occupied = {
            agent.cell.coordinate
            for agent in self.model.agents
            if isinstance(agent, Car) and agent is not self
        }
        if self.model.ambulance is not None and self.model.ambulance.landing is not None:
            occupied.add(self.model.ambulance.landing)
        try:
            route = self.model.find_route(
                self.cell.coordinate, self.destination, avoid=occupied
            )
        except nx.NetworkXNoPath:
            return False
        self.route = route
        self.route_index = 0
        return True


class Taxi(Car):
    """Recoge un pasajero en una D y lo lleva a otra D."""

    kind = "taxi"

    def __init__(self, model, cell, pickup, dropoff):
        super().__init__(model, cell, pickup)
        self.dropoff = dropoff
        self.has_passenger = False

    def _arrive(self):
        if self.has_passenger:
            super()._arrive()
            return

        self.route = self.model.find_route(self.cell.coordinate, self.dropoff)
        self.route_index = 0
        self.destination = self.dropoff
        self.has_passenger = True


class Destination(FixedAgent):
    """Destination marker placed on the city grid."""

    def __init__(self, model, cell):
        super().__init__(model)
        self.cell = cell


class Obstacle(FixedAgent):
    """Building or other obstacle placed on the city grid."""

    def __init__(self, model, cell):
        super().__init__(model)
        self.cell = cell


class Monument(FixedAgent):
    """Landmark in the middle of the roundabout."""

    def __init__(self, model, cell):
        super().__init__(model)
        self.cell = cell


class Road(FixedAgent):
    """Road cell and its permitted direction of travel."""

    def __init__(self, model, cell, direction="Left"):
        super().__init__(model)
        self.cell = cell
        self.direction = direction
