import unittest
from unittest.mock import patch

from city_server import app
from traffic_base.agent import Car
from traffic_base.ambulance import (
    EMERGENCY_INTERVAL, FLIGHT_HEIGHT, LANDING_HEIGHT, ROOFTOP_REST_STEPS,
)
from traffic_base.model import CityModel


class AmbulanceTests(unittest.TestCase):
    def test_ambulance_lands_and_returns_after_generation_stops(self):
        model = CityModel(EMERGENCY_INTERVAL + 1)
        states = set()
        reserved = False
        for _ in range(150):
            if not model.running:
                break
            model.step()
            ambulance = model.ambulance
            states.add(ambulance.state)
            if ambulance.state == "outbound":
                self.assertEqual(ambulance.altitude, FLIGHT_HEIGHT)
            if ambulance.state == "serving":
                self.assertEqual(ambulance.altitude, LANDING_HEIGHT)
                self.assertEqual((ambulance.x, ambulance.y), ambulance.landing)
            if ambulance.landing is not None:
                reserved = True
                x, y = ambulance.landing
                self.assertFalse(any(isinstance(agent, Car) for agent in model.grid[x, y].agents))

        self.assertTrue(reserved)
        self.assertIn("serving", states)
        self.assertIn("returning", states)
        self.assertFalse(model.running)
        self.assertEqual(ambulance.completed, 1)
        self.assertEqual(ambulance.state, "idle")
        self.assertIsNone(ambulance.landing)
        self.assertEqual((ambulance.x, ambulance.y), ambulance.home)

    def test_ambulance_rests_at_rooftop_before_next_dispatch(self):
        model = CityModel(250, spawn_interval=300)
        ambulance = model.ambulance
        while not (ambulance.completed and ambulance.state == "idle") and model.steps < 150:
            model.step()
        self.assertEqual(ambulance.completed, 1)
        self.assertEqual(ambulance.state, "idle")

        for _ in range(ROOFTOP_REST_STEPS - 1):
            model.step()
            self.assertEqual(ambulance.state, "idle")
            self.assertEqual((ambulance.x, ambulance.y), ambulance.home)

        for _ in range(EMERGENCY_INTERVAL):
            model.step()
            if ambulance.state == "takeoff":
                break
        self.assertEqual(ambulance.state, "takeoff")

    def test_state_and_step_report_altitude_and_reset(self):
        model = CityModel(EMERGENCY_INTERVAL + 1, spawn_interval=100)
        with patch("city_server.city_model", model):
            client = app.test_client()
            initial = client.get("/state").get_json()["ambulance"]
            self.assertEqual(initial["state"], "idle")
            for _ in range(EMERGENCY_INTERVAL):
                response = client.post("/step")
                self.assertEqual(response.status_code, 200)

            dispatched = response.get_json()["ambulance"]
            self.assertEqual(dispatched["state"], "takeoff")
            self.assertIsNotNone(dispatched["landing"])
            flying = client.post("/step").get_json()["ambulance"]
            self.assertGreater(flying["altitude"], initial["altitude"])
            reset = client.post("/reset", json={"durationSteps": 10}).get_json()
            self.assertEqual(reset["ambulance"], initial)
