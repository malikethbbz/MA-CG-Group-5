from pathlib import Path

from flask import Flask, abort, jsonify, request, send_file
from flask_cors import CORS

from traffic_base.agent import Car, Destination, Obstacle, Road, Taxi
from traffic_base.model import CityModel


app = Flask(__name__)
CORS(app, origins=["http://localhost:5174", "http://127.0.0.1:5174"])

city_model = CityModel()

ASSET_DIRECTORY = Path(__file__).resolve().parent / "modelos3d" / "cyberpunk_city_obj"
CITY_ASSETS = {
    "buildings.obj": ASSET_DIRECTORY / "Cyberpunk_City.obj",
    "buildings.mtl": ASSET_DIRECTORY / "Cyberpunk_City.mtl",
    "gradient.png": ASSET_DIRECTORY / "Textures" / "low-poly-256-Gradient.png",
}
PSX_DIRECTORY = Path(__file__).resolve().parent / "modelos3d" / "psx_cyberpunk_neon_city_obj"
PSX_MODELS = PSX_DIRECTORY / "Models" / "OBJ"
for name, folder in {
    "road_4m": "Street_modules",
    "road_line_4m": "Street_modules",
    "road_crosswalk_4m": "Street_modules",
}.items():
    for extension in ("obj", "mtl"):
        CITY_ASSETS[f"psx-{name}.{extension}"] = PSX_MODELS / folder / f"{name}.{extension}"
for name in (
    "asphalt_wet", "concrete_dark", "paint_black", "roofing_tar", "visor_tint",
    "road_marking", "road_crosswalk", "cladding_dark", "paint_green",
    "paint_yellow", "plastic_black", "tube_cyan", "tube_red", "sidewalk_tile",
):
    CITY_ASSETS[f"psx-{name}.png"] = PSX_DIRECTORY / "Textures" / f"{name}.png"


@app.get("/city-assets/<name>")
def city_asset(name):
    path = CITY_ASSETS.get(name)
    if path is None or not path.is_file():
        abort(404)
    return send_file(path)


def get_state():
    # Preparar el estado de Mesa que se envía a la vista WebGL.
    cars = []
    obstacles = []
    destinations = []

    for cell in city_model.grid.all_cells.cells:
        x, y = cell.coordinate
        for agent in cell.agents:
            if isinstance(agent, Car):
                cars.append(
                    {
                        "id": str(agent.unique_id),
                        "x": x,
                        "y": y,
                        "direction": agent.direction,
                        "kind": agent.kind,
                        "hasPassenger": isinstance(agent, Taxi) and agent.has_passenger,
                        "destination": {"x": agent.destination[0], "y": agent.destination[1]},
                        "route": [
                            {"x": position[0], "y": position[1]}
                            for position in agent.route[agent.route_index:]
                        ],
                    }
                )
            elif isinstance(agent, Obstacle):
                obstacles.append({"x": x, "y": y})
            elif isinstance(agent, Destination):
                destinations.append({"x": x, "y": y})

    ambulance = city_model.ambulance
    return {
        "ambulance": {
            "x": ambulance.x,
            "y": ambulance.y,
            "altitude": ambulance.altitude,
            "heading": {"x": ambulance.heading[0], "y": ambulance.heading[1]},
            "state": ambulance.state,
            "landing": {"x": ambulance.landing[0], "y": ambulance.landing[1]} if ambulance.landing else None,
            "completed": ambulance.completed,
        } if ambulance else None,
        "width": city_model.width,
        "height": city_model.height,
        "map": city_model.map_rows,
        # Mapa de calor: enviar los conteos de Mesa a la página.
        "heatmap": city_model.heatmap,
        "step": city_model.steps,
        "cars": cars,
        "obstacles": obstacles,
        "destinations": destinations,
        "carsCreated": city_model.cars_created,
        "carsArrived": city_model.cars_arrived,
        "trafficWaitSteps": city_model.traffic_wait_steps,
        "intersectionWaitSteps": city_model.intersection_wait_steps,
        "signalWaitSteps": city_model.signal_wait_steps,
        "trafficLights": [
            {
                "x": min(x for x, _ in crossing),
                "y": min(y for _, y in crossing),
                "phase": city_model.traffic_light_phase(crossing),
            }
            for crossing in city_model.traffic_light_groups
        ],
        "spawnInterval": city_model.spawn_interval,
        "averageTripSteps": (
            city_model.completed_trip_steps / city_model.cars_arrived
            if city_model.cars_arrived else None
        ),
        "durationSteps": city_model.duration_steps,
        "running": city_model.running,
        "acceptingCars": city_model.accepting_cars,
        "stopReason": city_model.stop_reason,
    }


@app.get("/state")
def state():
    # Consultar el estado sin avanzar la simulación.
    return jsonify(get_state())


@app.post("/step")
def step():
    # Mapa de calor: avanzar Mesa y devolver los conteos actualizados.
    if not city_model.running:
        return jsonify({"message": "La simulación terminó. Reiníciala para volver a avanzar."}), 409
    city_model.step()
    return jsonify(get_state())


@app.post("/reset")
def reset():
    global city_model

    # Validar la duración y el intervalo elegidos en la interfaz.
    if isinstance(request.json, dict) and "cars" in request.json:
        return jsonify({"message": "Usa 'durationSteps' en lugar del límite de carros."}), 400

    try:
        raw_duration = request.json.get("durationSteps", 100)
        if isinstance(raw_duration, bool) or not isinstance(
            raw_duration, (int, str)
        ):
            raise ValueError
        duration_steps = int(raw_duration)
    except (AttributeError, TypeError, ValueError):
        return jsonify({"message": "La duración debe ser un entero positivo."}), 400

    if duration_steps < 1:
        return jsonify({"message": "La duración debe ser un entero positivo."}), 400

    try:
        raw_spawn_interval = request.json.get("spawnInterval", 10)
        if isinstance(raw_spawn_interval, bool) or not isinstance(
            raw_spawn_interval, (int, str)
        ):
            raise ValueError
        spawn_interval = int(raw_spawn_interval)
    except (AttributeError, TypeError, ValueError):
        return jsonify(
            {"message": "The 'spawnInterval' value must be a positive integer."}
        ), 400

    if spawn_interval < 1:
        return jsonify(
            {"message": "The 'spawnInterval' value must be a positive integer."}
        ), 400

    # Mapa de calor: un modelo nuevo empieza con los conteos en cero.
    city_model = CityModel(duration_steps, spawn_interval=spawn_interval)
    return jsonify(get_state())


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8586, debug=False)
