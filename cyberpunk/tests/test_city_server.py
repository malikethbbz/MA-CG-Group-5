import unittest
from unittest.mock import patch

from city_server import app
from traffic_base.agent import Car, DIRECTION_OFFSETS, Traffic_Light
from traffic_base.model import CityModel


class CityServerTests(unittest.TestCase):
    def test_metrics_show_completed_trip_and_reset(self):
        model = CityModel(1)
        car = Car(model, model.grid[(4, 22)], (5, 22))
        with patch("city_server.city_model", model):
            client = app.test_client()
            before = client.get("/state").get_json()
            self.assertEqual(before["carsArrived"], 0)
            self.assertIsNone(before["averageTripSteps"])
            car.step()
            after = client.get("/state").get_json()
            self.assertEqual(after["carsArrived"], 1)
            self.assertEqual(after["averageTripSteps"], 1)
            reset = client.post("/reset", json={"cars": 1}).get_json()
            self.assertEqual(reset["carsArrived"], 0)
            self.assertEqual(reset["trafficWaitSteps"], 0)
            self.assertEqual(reset["signalWaitSteps"], 0)
            self.assertEqual(reset["intersectionWaitSteps"], 0)
            self.assertIsNone(reset["averageTripSteps"])

    def test_signal_approaches_match_graph_edges_including_intersections(self):
        model = CityModel(1)
        Traffic_Light(model, model.grid[(7, 16)], state=False)
        with patch("city_server.city_model", model):
            lights = app.test_client().get("/state").get_json()["trafficLights"]
        for light in lights:
            x, y = light["x"], light["y"]
            expected = {
                direction for direction, (dx, dy) in DIRECTION_OFFSETS.items()
                if model.road_graph.has_edge((x - dx, y - dy), (x, y))
            }
            self.assertEqual(set(light["approaches"]), expected)
        intersection = next(light for light in lights if (light["x"], light["y"]) == (7, 16))
        self.assertEqual(set(intersection["approaches"]), {"Right", "Down"})

    def test_state_exposes_remaining_route_and_updates_after_rerouting(self):
        model = CityModel(2)
        car = Car(model, model.grid[(1, 22)], (10, 10))
        Car(model, model.grid[(2, 22)], (10, 10))
        with patch("city_server.city_model", model):
            client = app.test_client()

            def car_state():
                return next(item for item in client.get("/state").get_json()["cars"]
                            if item["id"] == str(car.unique_id))

            before = car_state()
            self.assertEqual(before["destination"], {"x": 10, "y": 10})
            self.assertEqual(before["route"][0], {"x": 1, "y": 22})
            self.assertEqual(before["route"][1], {"x": 2, "y": 22})
            for _ in range(3):
                car.step()
            after = car_state()
            self.assertEqual(after["route"][0], {"x": after["x"], "y": after["y"]})
            self.assertEqual(after["route"][-1], after["destination"])
            self.assertNotIn({"x": 2, "y": 22}, after["route"])

    def test_finished_simulation_rejects_steps_and_can_be_reset(self):
        with patch("city_server.city_model", CityModel(0)):
            client = app.test_client()
            state = client.get("/state").get_json()
            self.assertFalse(state["running"])
            self.assertFalse(state["acceptingCars"])
            self.assertEqual(state["stopReason"], "limit")
            response = client.post("/step")
            self.assertEqual(response.status_code, 409)
            self.assertIn("terminó", response.get_json()["message"])
            self.assertEqual(client.get("/state").get_json()["step"], 0)
            response = client.post("/reset", json={"cars": 1})
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.get_json()["running"])
            self.assertTrue(response.get_json()["acceptingCars"])

