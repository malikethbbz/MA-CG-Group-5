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

    def test_taxi_picks_up_and_drops_off_at_different_destinations(self):
        model = CityModel(10)
        self.assertEqual(model._spawn_car(), 4)
        with patch("city_server.city_model", model):
            client = app.test_client()

            def taxis():
                return [car for car in client.get("/state").get_json()["cars"]
                        if car["kind"] == "taxi"]

            pickup, = taxis()
            self.assertFalse(pickup["hasPassenger"])
            taxi = next(car for car in model.agents if str(car.unique_id) == pickup["id"])
            markers = model.road_graph.nodes
            self.assertTrue(markers[taxi.destination]["destination_markers"].isdisjoint(
                markers[taxi.dropoff]["destination_markers"]
            ))

            with patch.object(model, "signal_allows_move", return_value=True):
                for car in list(model.agents):
                    if isinstance(car, Car) and car is not taxi:
                        car.remove()
                for _ in range(len(taxi.route) - 1):
                    taxi.step()
                dropoff, = taxis()
                self.assertEqual(dropoff["id"], pickup["id"])
                self.assertTrue(dropoff["hasPassenger"])
                self.assertEqual(dropoff["route"][0], pickup["destination"])
                self.assertNotEqual(dropoff["destination"], pickup["destination"])
                self.assertEqual(model.cars_arrived, 0)
                for _ in range(len(taxi.route) - 1):
                    taxi.step()

            self.assertEqual(taxis(), [])
            self.assertEqual(model.cars_arrived, 1)
            self.assertEqual(model.completed_trip_steps, taxi.trip_steps)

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
            for x, y in ((0, 0), (0, 34), (35, 0), (35, 34)):
                self.assertEqual(state["heatmap"][state["height"] - y - 1][x], 1)
            self.assertGreater(sum(map(sum, state["heatmap"])), 4)
            reset = client.post("/reset", json={"durationSteps": 1}).get_json()
            self.assertEqual(sum(map(sum, reset["heatmap"])), 0)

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

