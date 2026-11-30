import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from city_server import app


class CityAssetTests(unittest.TestCase):
    def test_only_known_existing_assets_are_served(self):
        with tempfile.TemporaryDirectory() as directory:
            asset = Path(directory) / "buildings.mtl"
            asset.write_text("test material", encoding="utf-8")
            with patch("city_server.CITY_ASSETS", {"buildings.mtl": asset, "missing": asset.parent / "missing"}):
                client = app.test_client()
                response = client.get("/city-assets/buildings.mtl")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.data, b"test material")
                response.close()
                self.assertEqual(client.get("/city-assets/missing").status_code, 404)
                self.assertEqual(client.get("/city-assets/unknown").status_code, 404)
