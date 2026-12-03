import json
import os
from pathlib import Path

import requests
from flask import Flask, abort, jsonify, request, send_file
from flask_cors import CORS

from traffic_base.agent import Car, Destination, Obstacle, Road
from traffic_base.model import CityModel


app = Flask(__name__)
# /metrics es abierto para que otro sistema pueda consultarlo con fetch.
CORS(app, resources={
    r"/metrics": {"origins": "*"},
    r"/*": {"origins": ["http://localhost:5174", "http://127.0.0.1:5174",
                        "http://localhost:5173", "http://127.0.0.1:5173"]},
})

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

    return {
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
        "carsActive": len(cars),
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


def active_cars():
    return sum(isinstance(agent, Car) for agent in city_model.agents)


@app.get("/metrics")
def metrics():
    # Concurso: los tres contadores que consulta el otro sistema.
    return jsonify({
        "totalGenerated": city_model.cars_created,
        "arrived": city_model.cars_arrived,
        "inMap": active_cars(),
    })


# Concurso: datos del equipo y URL del API; se cambian con variables de entorno.
CONTEST_URL = os.environ.get("CONTEST_API_URL", "http://localhost:5000/api/")
CONTEST_ENDPOINT = "validate_attempt"
CONTEST_TEAM = {
    "year": int(os.environ.get("CONTEST_YEAR", "2026")),
    "classroom": int(os.environ.get("CONTEST_CLASSROOM", "5502")),
    "name": os.environ.get("CONTEST_TEAM_NAME", "Equipo 5"),
}


@app.post("/contest/validate")
def contest_validate():
    # Concurso: enviar al API del profesor los tres contadores actuales.
    data = {
        **CONTEST_TEAM,
        "current_cars": active_cars(),
        "total_arrived": city_model.cars_arrived,
        "total_spawned": city_model.cars_created,
    }
    try:
        response = requests.post(
            CONTEST_URL + CONTEST_ENDPOINT,
            data=json.dumps(data),
            headers={"Content-Type": "application/json"},
            timeout=5,
        )
    except requests.RequestException as error:
        return jsonify({"sent": data, "message": f"No se pudo contactar al API: {error}"}), 502
    try:
        body = response.json()
    except ValueError:
        body = response.text
    return jsonify({"sent": data, "status": response.status_code, "response": body})


@app.post("/stop")
def stop():
    # Detener: no se generan más carros; los que están en el mapa terminan su viaje.
    if city_model.accepting_cars:
        city_model.accepting_cars = False
        city_model.stop_reason = "stopped"
        if not active_cars():
            city_model.running = False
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
    import os

    app.run(
        host=os.environ.get("FLASK_HOST", "127.0.0.1"),
        port=int(os.environ.get("FLASK_PORT", "8586")),
        debug=False,
    )
