import json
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
            reset = client.post("/reset", json={"durationSteps": 1}).get_json()
            self.assertEqual(reset["carsArrived"], 0)
            self.assertEqual(reset["trafficWaitSteps"], 0)
            self.assertEqual(reset["intersectionWaitSteps"], 0)
            self.assertEqual(reset["signalWaitSteps"], 0)
            self.assertIsNone(reset["averageTripSteps"])

    def test_state_exposes_remaining_route_after_a_car_moves(self):
        model = CityModel(2)
        start = model.spawn_points[0]
        destination = model.reachable_destinations[start][-1]
        car = Car(model, model.grid[start], destination)
        with patch("city_server.city_model", model):
            client = app.test_client()

            def car_state():
                return next(item for item in client.get("/state").get_json()["cars"]
                            if item["id"] == str(car.unique_id))

            before = car_state()
            self.assertEqual(before["destination"], {"x": destination[0], "y": destination[1]})
            self.assertEqual(before["route"][0], {"x": start[0], "y": start[1]})
            car.step()
            after = car_state()
            self.assertEqual(after["route"][0], {"x": after["x"], "y": after["y"]})
            self.assertEqual(after["route"][-1], after["destination"])
            self.assertEqual(len(after["route"]), len(before["route"]) - 1)

    def test_heatmap_follows_map_rows_and_resets(self):
        with patch("city_server.city_model", CityModel(100)):
            client = app.test_client()
            state = client.get("/state").get_json()
            self.assertEqual(len(state["heatmap"]), state["height"])
            self.assertTrue(all(len(row) == state["width"] for row in state["heatmap"]))
            self.assertEqual(sum(map(sum, state["heatmap"])), 0)
            for _ in range(10):
                response = client.post("/step")
                self.assertEqual(response.status_code, 200)
            state = response.get_json()
            self.assertEqual(state["carsCreated"], 4)
            for x, y in ((0, 0), (0, 36), (35, 0), (35, 36)):
                self.assertEqual(state["heatmap"][state["height"] - y - 1][x], 1)
            self.assertGreater(sum(map(sum, state["heatmap"])), 4)
            reset = client.post("/reset", json={"durationSteps": 1}).get_json()
            self.assertEqual(sum(map(sum, reset["heatmap"])), 0)

    def test_metrics_and_stop_for_the_contest(self):
        model = CityModel(100)
        with patch("city_server.city_model", model):
            client = app.test_client()
            self.assertEqual(
                client.get("/metrics").get_json(),
                {"totalGenerated": 0, "arrived": 0, "inMap": 0},
            )
            for _ in range(10):
                client.post("/step")
            metrics = client.get("/metrics")
            self.assertEqual(metrics.headers["Access-Control-Allow-Origin"], "*")
            self.assertEqual(
                metrics.get_json(), {"totalGenerated": 4, "arrived": 0, "inMap": 4}
            )
            stopped = client.post("/stop").get_json()
            self.assertFalse(stopped["acceptingCars"])
            self.assertEqual(stopped["stopReason"], "stopped")
            self.assertTrue(stopped["running"])
            for _ in range(20):
                client.post("/step")
            self.assertEqual(client.get("/metrics").get_json()["totalGenerated"], 4)

    def test_contest_validate_sends_the_three_counters(self):
        model = CityModel(100)
        for _ in range(10):
            model.step()
        with patch("city_server.city_model", model), \
                patch("city_server.requests.post") as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {"ok": True}
            result = app.test_client().post("/contest/validate").get_json()
        sent = json.loads(post.call_args.kwargs["data"])
        self.assertEqual(sent["current_cars"], 4)
        self.assertEqual(sent["total_spawned"], 4)
        self.assertEqual(sent["total_arrived"], 0)
        self.assertEqual(post.call_args.args[0], "http://localhost:5000/api/validate_attempt")
        self.assertEqual(result["status"], 200)

    def test_contest_validate_reports_an_unreachable_api(self):
        import requests
        with patch("city_server.requests.post", side_effect=requests.ConnectionError("down")):
            response = app.test_client().post("/contest/validate")
        self.assertEqual(response.status_code, 502)

    def test_reset_accepts_positive_duration_and_rejects_invalid_values(self):
        client = app.test_client()
        response = client.post("/reset", json={"durationSteps": 1000})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["durationSteps"], 1000)
        for duration in (0, -1, 1.5, True):
            with self.subTest(duration=duration):
                response = client.post("/reset", json={"durationSteps": duration})
                self.assertEqual(response.status_code, 400)
        self.assertEqual(client.post("/reset", json={"cars": 8}).status_code, 400)

    def test_duration_does_not_limit_total_cars(self):
        client = app.test_client()
        response = client.post("/reset", json={"durationSteps": 3, "spawnInterval": 1})
        self.assertEqual(response.status_code, 200)
        for _ in range(3):
            response = client.post("/step")
            self.assertEqual(response.status_code, 200)

        state = response.get_json()
        self.assertEqual(state["durationSteps"], 3)
        self.assertGreater(state["carsCreated"], 8)
        self.assertFalse(state["acceptingCars"])
        self.assertEqual(state["stopReason"], "duration")

    def test_spawn_interval_one_generates_cars_each_step(self):
        client = app.test_client()
        response = client.post("/reset", json={"durationSteps": 10, "spawnInterval": 1})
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
                    json={"durationSteps": 10, "spawnInterval": spawn_interval},
                )
                self.assertEqual(response.status_code, 400)

