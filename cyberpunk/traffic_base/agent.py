import networkx as nx
from mesa.discrete_space import CellAgent, FixedAgent


DIRECTION_OFFSETS = {
    "Right": (1, 0),
    "Left": (-1, 0),
    "Up": (0, 1),
    "Down": (0, -1),
}

STRAIGHT_COST = 1
SIDEWAYS_COST = 1.5


def is_legal_move(move, from_direction, to_direction):
    """Reject moves against either road direction or into the opposite lane."""
    from_x, from_y = DIRECTION_OFFSETS[from_direction]
    to_x, to_y = DIRECTION_OFFSETS[to_direction]
    if move[0] * from_x + move[1] * from_y < 0:
        return False
    if move[0] * to_x + move[1] * to_y < 0:
        return False
    return (to_x, to_y) != (-from_x, -from_y)


class Car(CellAgent):
    """Vehicle that follows a route to its assigned destination."""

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
            direction for direction, offset in DIRECTION_OFFSETS.items()
            if offset == (dx, dy)
        )

    def step(self):
        self.trip_steps += 1
        next_position = self.route[self.route_index + 1]
        blocked = self._movement_block(next_position)
        if blocked == "traffic":
            self.blocked_steps += 1
            if self.blocked_steps < self.REROUTE_AFTER:
                self._record_wait("traffic")
                return
            self.blocked_steps = 0
            if not self._reroute():
                self._record_wait("traffic")
                return
            next_position = self.route[1]
            blocked = self._movement_block(next_position)
        if blocked:
            self._record_wait(blocked)
            self.blocked_steps = 0
            return

        self.blocked_steps = 0
        x, y = self.cell.coordinate
        offset = (next_position[0] - x, next_position[1] - y)
        self.direction = next(
            direction for direction, movement in DIRECTION_OFFSETS.items()
            if movement == offset
        )
        self.cell = self.model.grid[next_position]
        self.route_index += 1
        if next_position == self.destination:
            self.model.cars_arrived += 1
            self.model.completed_trip_steps += self.trip_steps
            self.remove()

    def _record_wait(self, reason):
        if reason == "traffic":
            self.model.traffic_wait_steps += 1
        else:
            self.model.signal_wait_steps += 1
        if self.cell.coordinate in self.model.intersections_by_cell:
            self.model.intersection_wait_steps += 1

    def _movement_block(self, next_position):
        crossing = self.model.intersections_by_cell.get(next_position)
        entering = crossing is not None and self.cell.coordinate not in crossing
        points = [next_position]
        if entering:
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

        for distance, point in enumerate(points, start=1):
            agents = self.model.grid[point].agents
            if (
                any(isinstance(agent, Car) and agent is not self for agent in agents)
                or self.model.exit_reserved(point, exclude=self)
            ):
                return "traffic"
            if any(isinstance(agent, Traffic_Light) and not agent.state for agent in agents):
                return "signal"
            # Leave enough time to reach an independent signal before it changes.
            if entering and self.model.steps > 0 and any(
                isinstance(agent, Traffic_Light)
                and not agent.coordinated
                and (-self.model.steps) % agent.timeToChange < distance
                for agent in agents
            ):
                return "signal"
        return None

    def _reroute(self):
        occupied = {
            agent.cell.coordinate
            for agent in self.model.agents
            if isinstance(agent, Car) and agent is not self
        }
        try:
            route = self.model.find_route(
                self.cell.coordinate, self.destination, avoid=occupied
            )
        except nx.NetworkXNoPath:
            return False
        self.route = route
        self.route_index = 0
        return True


class Traffic_Light(FixedAgent):
    """Traffic light placed on the city grid."""

    def __init__(self, model, cell, state=False, timeToChange=10, coordinated=False):
        super().__init__(model)
        self.cell = cell
        self.state = state
        self.timeToChange = timeToChange
        self.coordinated = coordinated

    def step(self):
        if not self.coordinated and self.model.steps % self.timeToChange == 0:
            self.state = not self.state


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


class Road(FixedAgent):
    """Road cell and its permitted direction of travel."""

    def __init__(self, model, cell, direction="Left"):
        super().__init__(model)
        self.cell = cell
        self.direction = direction
