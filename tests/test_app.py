"""Offline integration and security regression tests; no live credentials needed."""
import os
import unittest
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

import requests
from app import app, API_BASE, SEARCH_PATH


class RecipeTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {"RECIPE_DEMO_MODE": "1", "SPOONACULAR_API_KEY": ""})
        self.env.start()
        self.addCleanup(self.env.stop)
        app.config.update(TESTING=True)
        self.client = app.test_client()

    def test_home_labels_demo(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Offline demonstration", response.data)

    def test_search_returns_matching_recipe(self):
        response = self.client.post("/", data={"query": "chickpeas"})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Lemon chickpea salad", response.data)
        self.assertNotIn(b"Salmon and green beans", response.data)

    def test_ingredient_exclusion(self):
        response = self.client.post("/", data={"query": "omelette", "intolerance[]": "Egg"})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"No matching recipes", response.data)

    def test_diet_filter(self):
        response = self.client.post("/", data={"diet[]": "Vegan", "query": "salmon"})
        self.assertIn(b"No matching recipes", response.data)

    def test_pagination(self):
        url = API_BASE + SEARCH_PATH + "?number=3&offset=3"
        response = self.client.post("/get_recipes", data={"url": url})
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual([r["id"] for r in data["data"]], [4, 5, 6])
        self.assertEqual(data["paginateData"]["total"], 8)
        next_url = data["paginateData"]["next_page"]
        self.assertEqual(parse_qs(urlsplit(next_url).query)["offset"], ["6"])
        self.assertNotIn("apiKey", next_url)
        last = self.client.post("/get_recipes", data={"url": next_url}).get_json()
        self.assertEqual([r["id"] for r in last["data"]], [7, 8])
        self.assertFalse(last["paginateData"]["next_page"])

    def test_external_urls_rejected_without_network(self):
        urls = [
            "http://127.0.0.1/",
            "https://example.com/recipes/complexSearch",
            "https://api.spoonacular.com@example.com/recipes/complexSearch",
            "https://api.spoonacular.com/other",
            API_BASE + SEARCH_PATH + "?apiKey=unexpected",
            API_BASE + SEARCH_PATH + "?offset=-1",
            API_BASE + SEARCH_PATH + "?number=1000",
            API_BASE + SEARCH_PATH + "?offset=1&offset=2",
        ]
        with patch("app.requests.get") as get:
            for url in urls:
                with self.subTest(url=url):
                    response = self.client.post("/get_recipes", data={"url": url})
                    self.assertEqual(response.status_code, 400)
            get.assert_not_called()

    def test_summary_and_invalid_ids(self):
        response = self.client.post("/get_recipe_summary", data={"recipe_id": "1"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("chickpeas", response.get_json()["recipe_summary"])
        for invalid in ("../1", "a", ""):
            self.assertEqual(self.client.post("/get_recipe_summary", data={"recipe_id": invalid}).status_code, 400)
        self.assertEqual(self.client.post("/get_recipe_summary", data={"recipe_id": "999"}).status_code, 404)

    def test_offline_mode_never_calls_network(self):
        with patch("app.requests.get") as get:
            self.client.post("/", data={"query": ""})
            self.client.post("/get_recipe_summary", data={"recipe_id": "1"})
            get.assert_not_called()

    def test_live_mode_mocked_request_encodes_parameters_and_hides_key(self):
        fake = Mock(status_code=200)
        fake.json.return_value = {"results": [{"id": 42, "title": "Example"}],
                                  "number": 12, "offset": 0, "totalResults": 30}
        with patch.dict(os.environ, {"RECIPE_DEMO_MODE": "0", "SPOONACULAR_API_KEY": "TEST_ONLY"}):
            with patch("app.requests.get", return_value=fake) as get:
                response = self.client.post("/", data={"query": "a&b", "intolerance[]": "Egg"})
                self.assertEqual(response.status_code, 200)
                args, kwargs = get.call_args
                self.assertEqual(args[0], API_BASE + SEARCH_PATH)
                self.assertEqual(kwargs["params"]["query"], "a&b")
                self.assertEqual(kwargs["params"]["intolerances"], "Egg")
                self.assertEqual(kwargs["params"]["apiKey"], "TEST_ONLY")
                self.assertFalse(kwargs["allow_redirects"])
                self.assertEqual(kwargs["timeout"], (5, 15))
                self.assertNotIn(b"TEST_ONLY", response.data)

    def test_live_timeout_is_handled(self):
        with patch.dict(os.environ, {"RECIPE_DEMO_MODE": "0", "SPOONACULAR_API_KEY": "TEST_ONLY"}):
            with patch("app.requests.get", side_effect=requests.Timeout):
                response = self.client.post("/", data={"query": "test"})
                self.assertEqual(response.status_code, 502)
                self.assertNotIn(b"TEST_ONLY", response.data)

    def test_summary_sanitization(self):
        fake = Mock(status_code=200)
        fake.json.return_value = {"summary": '<b>Example</b><img src=x onerror=alert(1)><a href="javascript:alert(1)">link</a>'}
        with patch.dict(os.environ, {"RECIPE_DEMO_MODE": "0", "SPOONACULAR_API_KEY": "TEST_ONLY"}):
            with patch("app.requests.get", return_value=fake):
                summary = self.client.post("/get_recipe_summary", data={"recipe_id": "42"}).get_json()["recipe_summary"]
                self.assertIn("<b>Example</b>", summary)
                self.assertNotIn("onerror", summary)
                self.assertNotIn("javascript:", summary)


if __name__ == "__main__":
    unittest.main()
