"""Compare the crossing rule against checking only the next cell."""

from contextlib import nullcontext
from random import Random
from unittest.mock import patch

from .agent import Car
from .model import CityModel


class ComparisonCity(CityModel):
    def __init__(self, duration_steps, seed):
        super().__init__(duration_steps, seed=seed)
        # Aislar la regla de cruces de los cierres de calle por ambulancias.
        if self.ambulance is not None:
            self.ambulance.remove()
            self.ambulance = None
        self.demand_random = Random(seed)
        self.demand = []

    def _spawn_car(self):
        previous = {car for car in self.agents if isinstance(car, Car)}
        with patch.object(self.random, "choice", side_effect=self.demand_random.choice):
            spawned = super()._spawn_car()
        if spawned:
            new_cars = sorted(
                (car for car in self.agents if isinstance(car, Car) and car not in previous),
                key=lambda car: car.unique_id,
            )
            self.demand.extend(
                (car.cell.coordinate, car.destination) for car in new_cars
            )
        return spawned


def next_cell_only(car, position):
    agents = car.model.grid[position].agents
    if any(isinstance(agent, Car) for agent in agents):
        return "traffic"
    return None


def run_trial(seed, *, crossing_rule, duration_steps=50, max_steps=1000):
    model = ComparisonCity(duration_steps, seed)
    movement = nullcontext() if crossing_rule else patch.object(Car, "_movement_block", next_cell_only)
    reservation = nullcontext() if crossing_rule else patch.object(CityModel, "exit_reserved", return_value=False)
    with movement, reservation:
        for _ in range(max_steps):
            if not model.running:
                break
            model.step()
    return model


def main():
    pairs = []
    skipped = 0
    for seed in range(10):
        baseline = run_trial(seed, crossing_rule=False)
        improved = run_trial(seed, crossing_rule=True)
        if (
            baseline.running or improved.running
            or baseline.cars_arrived != 20 or improved.cars_arrived != 20
            or baseline.demand != improved.demand
        ):
            skipped += 1
            continue
        pairs.append((baseline, improved))

    if not pairs:
        raise RuntimeError("No hubo simulaciones completas con la misma demanda para comparar.")

    print(f"Comparaciones completas con los mismos inicios y destinos: {len(pairs)}; excluidas: {skipped}")
    print("Promedios por simulación de 20 carros (10 semillas como máximo):")
    for label, index in (("Solo siguiente celda", 0), ("Regla de cruces", 1)):
        models = [pair[index] for pair in pairs]
        avg = lambda name: sum(getattr(model, name) for model in models) / len(models)
        trip = sum(model.completed_trip_steps / model.cars_arrived for model in models) / len(models)
        print(
            f"{label}: espera dentro de cruces={avg('intersection_wait_steps'):.1f}, "
            f"espera por tráfico={avg('traffic_wait_steps'):.1f}, "
            f"viaje promedio={trip:.1f}, pasos totales={avg('steps'):.1f}"
        )


if __name__ == "__main__":
    main()
