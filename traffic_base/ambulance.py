import math

from mesa import Agent

from .agent import Car, DIRECTION_OFFSETS, Obstacle

EMERGENCY_INTERVAL = 25
ROOFTOP_REST_STEPS = 40
ROOF_HEIGHT = 1.6  # Altura del modelo Nodo Vértice.
FLIGHT_HEIGHT = 10.0  # Por encima de la torre Arasaka.
LANDING_HEIGHT = -0.035
FLIGHT_SPEED = 2.0
CLIMB_SPEED = 1.5
SERVICE_STEPS = 5


class Ambulance(Agent):
    """Atiende una emergencia junto a un edificio y vuelve a su azotea."""

    @classmethod
    def for_city(cls, model):
        buildings = [agent.cell.coordinate for agent in model.agents if isinstance(agent, Obstacle)]
        roofs = [
            (x, y) for x, y in buildings
            if (x + model.height - 1 - y) % 5 == 0  # Nodo Vértice en WebGL.
            and min(x, y, model.width - 1 - x, model.height - 1 - y) <= 2
        ]
        if not roofs:
            return None

        home = min(roofs, key=lambda roof: (sum(roof), roof))
        safe_roads = set(model.road_graph) - set(model.spawn_points) - model.intersections_by_cell.keys()
        landing_spots = sorted({
            (x + dx, y + dy)
            for x, y in buildings if (x, y) != home
            for dx, dy in DIRECTION_OFFSETS.values()
            if (x + dx, y + dy) in safe_roads
            and model.road_graph.nodes[x + dx, y + dy]["directions"] <= DIRECTION_OFFSETS.keys()
        })
        if not landing_spots:
            return None
        return cls(model, home, landing_spots)

    def __init__(self, model, home, landing_spots):
        super().__init__(model)
        self.home = home
        self.x, self.y = home
        self.altitude = ROOF_HEIGHT
        self.heading = (0.0, 1.0)
        self.state = "idle"
        self.landing_spots = landing_spots
        self.landing = None
        self.service_left = 0
        self.completed = 0
        self.rest_until = 0

    def step(self):
        if self.state == "idle":
            if (
                self.model.accepting_cars
                and self.model.steps >= self.rest_until
                and self.model.steps % EMERGENCY_INTERVAL == 0
            ):
                self._dispatch()
        elif self.state == "takeoff":
            if self._change_altitude(FLIGHT_HEIGHT):
                self.state = "outbound"
        elif self.state == "outbound":
            if self._fly_to(self.landing):
                self.state = "landing"
        elif self.state == "landing":
            if self._change_altitude(LANDING_HEIGHT):
                self.service_left = SERVICE_STEPS
                self.state = "serving"
        elif self.state == "serving":
            self.service_left -= 1
            if self.service_left == 0:
                self.completed += 1
                self.state = "departing"
        elif self.state == "departing":
            if self._change_altitude(FLIGHT_HEIGHT):
                self.landing = None
                self.state = "returning"
        elif self.state == "returning":
            if self._fly_to(self.home):
                self.state = "docking"
        elif self.state == "docking":
            if self._change_altitude(ROOF_HEIGHT):
                self.state = "idle"
                self.rest_until = self.model.steps + ROOFTOP_REST_STEPS

    def _dispatch(self):
        # Reservar solo una celda libre que ningún carro necesite para salir de un cruce.
        available = [
            point for point in self.landing_spots
            if not any(isinstance(agent, Car) for agent in self.model.grid[point].agents)
            and not self.model.exit_reserved(point)
        ]
        if available:
            self.landing = self.random.choice(available)
            self.state = "takeoff"

    def _change_altitude(self, target):
        delta = target - self.altitude
        if abs(delta) <= CLIMB_SPEED:
            self.altitude = target
            return True
        self.altitude += math.copysign(CLIMB_SPEED, delta)
        return False

    def _fly_to(self, target):
        dx, dy = target[0] - self.x, target[1] - self.y
        distance = math.hypot(dx, dy)
        if distance:
            self.heading = dx / distance, dy / distance
        if distance <= FLIGHT_SPEED:
            self.x, self.y = target
            return True
        self.x += self.heading[0] * FLIGHT_SPEED
        self.y += self.heading[1] * FLIGHT_SPEED
        return False
