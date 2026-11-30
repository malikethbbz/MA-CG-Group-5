from flask import Flask, jsonify, request
from flask_cors import CORS

from traffic_base.agent import Car, Destination, Obstacle, Road, Traffic_Light
from traffic_base.model import CityModel


app = Flask(__name__)
CORS(app, origins=["http://localhost:5174", "http://127.0.0.1:5174"])

city_model = CityModel(0)


def get_state():
    cars = []
    traffic_lights = []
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
                    }
                )
            elif isinstance(agent, Traffic_Light):
                traffic_lights.append(
                    {"x": x, "y": y, "green": agent.state}
                )
            elif isinstance(agent, Obstacle):
                obstacles.append({"x": x, "y": y})
            elif isinstance(agent, Destination):
                destinations.append({"x": x, "y": y})

    return {
        "width": city_model.width,
        "height": city_model.height,
        "map": city_model.map_rows,
        "step": city_model.steps,
        "cars": cars,
        "trafficLights": traffic_lights,
        "obstacles": obstacles,
        "destinations": destinations,
        "carsCreated": city_model.cars_created,
        "carsArrived": city_model.cars_arrived,
        "carLimit": city_model.num_agents,
        "running": city_model.running,
        "stopReason": city_model.stop_reason,
    }


@app.get("/state")
def state():
    return jsonify(get_state())


@app.post("/step")
def step():
    if city_model.running:
        city_model.step()
    return jsonify(get_state())


@app.post("/reset")
def reset():
    global city_model

    try:
        number_of_cars = int(request.json.get("cars", 0))
    except (AttributeError, TypeError, ValueError):
        return jsonify({"message": "The 'cars' value must be an integer."}), 400

    if not 0 <= number_of_cars <= 500:
        return jsonify({"message": "The car limit must be between 0 and 500 (0 = no limit)."}), 400

    city_model = CityModel(number_of_cars)
    return jsonify(get_state())


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8586, debug=False)
