import unittest
from unittest.mock import patch

from city_server import app
from traffic_base.agent import Car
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
            self.assertEqual(len(before["trafficLights"]), 7)
            self.assertEqual(before["signalWaitSteps"], 0)
            for _ in range(len(car.route) - 1):
                car.step()
            after = client.get("/state").get_json()
            self.assertEqual(after["carsArrived"], 1)
            self.assertEqual(after["averageTripSteps"], len(car.route) - 1)
            reset = client.post("/reset", json={"cars": 1}).get_json()
            self.assertEqual(reset["carsArrived"], 0)
            self.assertEqual(reset["trafficWaitSteps"], 0)
            self.assertEqual(reset["intersectionWaitSteps"], 0)
            self.assertEqual(reset["signalWaitSteps"], 0)
            self.assertIsNone(reset["averageTripSteps"])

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
            self.assertEqual(state["spawnInterval"], 10)
            self.assertIsNone(state["stopReason"])
            for _ in range(10):
                response = client.post("/step")
                self.assertEqual(response.status_code, 200)
            self.assertEqual(response.get_json()["carsCreated"], 4)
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
        self.assertEqual(
            response.get_json()["message"],
            "El límite de carros debe estar entre 0 y 500.",
        )

    def test_car_limit_can_be_raised_above_the_default_eight(self):
        client = app.test_client()
        response = client.post("/reset", json={"cars": 100, "spawnInterval": 1})
        self.assertEqual(response.status_code, 200)
        for _ in range(3):
            response = client.post("/step")
            self.assertEqual(response.status_code, 200)

        self.assertEqual(response.get_json()["carLimit"], 100)
        self.assertGreater(response.get_json()["carsCreated"], 8)

    def test_spawn_interval_one_generates_cars_each_step(self):
        client = app.test_client()
        response = client.post("/reset", json={"cars": 8, "spawnInterval": 1})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["spawnInterval"], 1)

        response = client.post("/step")
        self.assertEqual(response.get_json()["carsCreated"], 4)
        response = client.post("/step")
        self.assertEqual(response.get_json()["carsCreated"], 8)

    def test_reset_rejects_invalid_spawn_intervals(self):
        client = app.test_client()
        for spawn_interval in (0, -1, 1.5, True):
            with self.subTest(spawn_interval=spawn_interval):
                response = client.post(
                    "/reset",
                    json={"cars": 8, "spawnInterval": spawn_interval},
                )
                self.assertEqual(response.status_code, 400)

