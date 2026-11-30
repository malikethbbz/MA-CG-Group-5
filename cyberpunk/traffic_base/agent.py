from mesa.discrete_space import CellAgent, FixedAgent


DIRECTION_OFFSETS = {
    "Right": (1, 0),
    "Left": (-1, 0),
    "Up": (0, 1),
    "Down": (0, -1),
}


class Car(CellAgent):
    """Vehicle that follows a route to its assigned destination."""

    def __init__(self, model, cell, destination):
        route = model.find_route(cell.coordinate, destination)
        if len(route) < 2:
            raise ValueError("A car must start away from its destination.")
        super().__init__(model)
        self.cell = cell
        self.destination = destination
        self.route = route
        self.route_index = 0
        dx = route[1][0] - route[0][0]
        dy = route[1][1] - route[0][1]
        self.direction = next(
            direction for direction, offset in DIRECTION_OFFSETS.items()
            if offset == (dx, dy)
        )

    def step(self):
        next_position = self.route[self.route_index + 1]
        next_cell = self.model.grid[next_position]
        next_agents = list(next_cell.agents)

        if any(isinstance(agent, Car) for agent in next_agents):
            return
        if any(
            isinstance(agent, Traffic_Light) and not agent.state
            for agent in next_agents
        ):
            return

        x, y = self.cell.coordinate
        offset = (next_position[0] - x, next_position[1] - y)
        self.direction = next(
            direction for direction, movement in DIRECTION_OFFSETS.items()
            if movement == offset
        )
        self.cell = next_cell
        self.route_index += 1
        if next_position == self.destination:
            self.model.cars_arrived += 1
            self.remove()


class Traffic_Light(FixedAgent):
    """Traffic light placed on the city grid."""

    def __init__(self, model, cell, state=False, timeToChange=10):
        super().__init__(model)
        self.cell = cell
        self.state = state
        self.timeToChange = timeToChange
        # "s" lights are green at the start of the shared cycle, "S" lights after them.
        self.goes_first = state

    def step(self):
        phase = self.model.steps % self.model.light_cycle
        if self.goes_first:
            self.state = phase < self.model.short_green
        else:
            self.state = phase >= self.model.short_green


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
