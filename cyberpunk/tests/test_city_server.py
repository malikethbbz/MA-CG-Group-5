import unittest
from unittest.mock import patch

from city_server import app
from traffic_base.agent import Car, DIRECTION_OFFSETS
from traffic_base.model import CityModel


class CityServerTests(unittest.TestCase):
    def test_metrics_show_completed_trip_and_reset(self):
        model = CityModel(1)
        start = model.spawn_points[0]
        destination = model.reachable_destinations[start][0]
        car = Car(model, model.grid[start], destination)
        with patch("city_server.city_model", model):
            client = app.test_client()
            before = client.get("/state").get_json()
            self.assertEqual(before["carsArrived"], 0)
            self.assertIsNone(before["averageTripSteps"])
            for _ in range(len(car.route) - 1):
                car.step()
            after = client.get("/state").get_json()
            self.assertEqual(after["carsArrived"], 1)
            self.assertEqual(after["averageTripSteps"], len(car.route) - 1)
            reset = client.post("/reset", json={"cars": 1}).get_json()
            self.assertEqual(reset["carsArrived"], 0)
            self.assertEqual(reset["trafficWaitSteps"], 0)
            self.assertEqual(reset["signalWaitSteps"], 0)
            self.assertEqual(reset["intersectionWaitSteps"], 0)
            self.assertIsNone(reset["averageTripSteps"])

    def test_signal_approaches_match_graph_edges_including_intersections(self):
        model = CityModel(1)
        with patch("city_server.city_model", model):
            lights = app.test_client().get("/state").get_json()["trafficLights"]
        self.assertEqual(len(lights), len(model.traffic_lights))
        for light in lights:
            x, y = light["x"], light["y"]
            expected = {
                direction for direction, (dx, dy) in DIRECTION_OFFSETS.items()
                if model.road_graph.has_edge((x - dx, y - dy), (x, y))
            }
            self.assertEqual(set(light["approaches"]), expected)

    def test_state_exposes_remaining_route_after_a_car_moves(self):
        model = CityModel(2)
        start = model.spawn_points[0]
        destination = (29, 33)
        car = Car(model, model.grid[start], destination)
        with patch("city_server.city_model", model):
            client = app.test_client()

            def car_state():
                return next(item for item in client.get("/state").get_json()["cars"]
                            if item["id"] == str(car.unique_id))

            before = car_state()
            self.assertEqual(before["destination"], {"x": 29, "y": 33})
            self.assertEqual(before["route"][0], {"x": start[0], "y": start[1]})
            car.step()
            after = car_state()
            self.assertEqual(after["route"][0], {"x": after["x"], "y": after["y"]})
            self.assertEqual(after["route"][-1], after["destination"])
            self.assertEqual(len(after["route"]), len(before["route"]) - 1)

    def test_zero_limit_is_unlimited_and_can_be_reset(self):
        with patch("city_server.city_model", CityModel(0)):
            client = app.test_client()
            state = client.get("/state").get_json()
            self.assertTrue(state["running"])
            self.assertTrue(state["acceptingCars"])
            self.assertEqual(state["carLimit"], 0)
            self.assertIsNone(state["stopReason"])
            for _ in range(10):
                response = client.post("/step")
                self.assertEqual(response.status_code, 200)
            self.assertEqual(response.get_json()["carsCreated"], 1)
            response = client.post("/reset", json={"cars": 1})
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.get_json()["running"])
            self.assertTrue(response.get_json()["acceptingCars"])

    def test_reset_accepts_large_car_limits_but_rejects_values_above_500(self):
        client = app.test_client()
        response = client.post("/reset", json={"cars": 500})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["carLimit"], 500)

        response = client.post("/reset", json={"cars": 501})
        self.assertEqual(response.status_code, 400)

