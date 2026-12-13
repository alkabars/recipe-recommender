"""Flask backend for the recipe recommender."""
import json
import os
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

import requests
from flask import Flask, render_template, request
import bleach
from demo_data import demo_get

app = Flask(__name__)
BASE_DIR = Path(__file__).resolve().parent
API_BASE = "https://api.spoonacular.com"
SEARCH_PATH = "/recipes/complexSearch"
SEARCH_FIELDS = {"query", "diet", "intolerances", "number", "offset"}
TIMEOUT = (5, 15)

with (BASE_DIR / "diets.json").open(encoding="utf-8") as file:
    diets = json.load(file)
with (BASE_DIR / "intolerances.json").open(encoding="utf-8") as file:
    intoleranceOptions = json.load(file)


class RecipeAPIError(Exception):
    def __init__(self, message, status=502):
        super().__init__(message)
        self.status = status


def demo_mode():
    return not os.environ.get("SPOONACULAR_API_KEY") or os.environ.get("RECIPE_DEMO_MODE") == "1"


def api_get(path, params=None):
    if demo_mode():
        try:
            return demo_get(path, params or {})
        except LookupError:
            raise RecipeAPIError("Recipe not found in demo dataset.", 404) from None
    key = os.environ.get("SPOONACULAR_API_KEY")
    if not key:
        raise RecipeAPIError("Recipe service is not configured.", 503)
    try:
        response = requests.get(
            API_BASE + path,
            params={**(params or {}), "apiKey": key},
            timeout=TIMEOUT,
            allow_redirects=False,
        )
        if response.status_code == 402:
            raise RecipeAPIError("Recipe service quota exceeded. Please try again later.", 402)
        if response.status_code != 200:
            raise RecipeAPIError("Recipe service is temporarily unavailable.")
        data = response.json()
        if not isinstance(data, dict):
            raise RecipeAPIError("Unexpected recipe service response.")
        return data
    except (requests.RequestException, ValueError):
        # Do not log the exception or request URL, which may contain a key.
        raise RecipeAPIError("Recipe service is temporarily unavailable.") from None


def pagination_params(raw_url):
    """Accept legacy pagination links, but never fetch a user-supplied URL."""
    try:
        parsed = urlsplit(raw_url)
        if (parsed.scheme != "https" or parsed.netloc != "api.spoonacular.com"
                or parsed.path != SEARCH_PATH or parsed.fragment):
            raise ValueError
        raw = parse_qs(parsed.query, max_num_fields=12)
        if set(raw) - SEARCH_FIELDS or any(len(v) != 1 for v in raw.values()):
            raise ValueError
        params = {k: v[0] for k, v in raw.items()}
        params["number"] = int(params.get("number", 100))
        params["offset"] = int(params.get("offset", 0))
        if not (1 <= params["number"] <= 100 and 0 <= params["offset"] <= 900):
            raise ValueError
        if any(len(str(v)) > 500 for v in params.values()):
            raise ValueError
        return params
    except (ValueError, TypeError):
        raise RecipeAPIError("Invalid pagination request.", 400) from None


def search_recipes(params):
    data = api_get(SEARCH_PATH, params)
    try:
        recipes = data["results"]
        total = int(data["totalResults"])
        next_offset = int(data["number"]) + int(data["offset"])
        if not isinstance(recipes, list) or total < 0 or next_offset <= 0:
            raise ValueError
    except (KeyError, TypeError, ValueError):
        raise RecipeAPIError("Unexpected recipe service response.") from None
    next_page = False
    if next_offset < total and next_offset <= 900:
        next_page = API_BASE + SEARCH_PATH + "?" + urlencode(
            {**params, "offset": next_offset}
        )
    return recipes, {"total": total, "showing_total": min(next_offset, total),
                     "next_page": next_page}


@app.route("/", methods=["POST", "GET"])
def index():
    source = request.form if request.method == "POST" else request.args
    diet = source.getlist("diet[]")
    intoleranceList = source.getlist("intolerance[]")
    query = source.get("query", "").strip()
    context = dict(diet=diet, intoleranceList=intoleranceList, diets=diets,
                   recipes=[], query=query, intoleranceOptions=intoleranceOptions,
                   demo=demo_mode())
    if request.method == "GET":
        return render_template("index.html", **context)
    params = {"number": 3 if demo_mode() else 12, "offset": 0}
    if query:
        params["query"] = query
    if diet:
        params["diet"] = ",".join(diet)
    if intoleranceList:
        params["intolerances"] = ",".join(intoleranceList)
    try:
        if any(len(str(v)) > 500 for v in params.values()):
            raise RecipeAPIError("Search parameters are too long.", 400)
        recipes, pagination = search_recipes(params)
        context.update(recipes=recipes, paginateData=pagination, status=200)
        return render_template("index.html", **context)
    except RecipeAPIError as exc:
        return render_template("index.html", **context,
                               error={"message": str(exc)}), exc.status


@app.route("/get_recipes", methods=["POST"])
def getRecipes():
    try:
        params = pagination_params(request.form.get("url", ""))
        recipes, pagination = search_recipes(params)
        return {"data": recipes, "status": 200, "paginateData": pagination}
    except RecipeAPIError as exc:
        return {"message": str(exc), "status": exc.status, "data": []}, exc.status


@app.route("/get_recipe_summary", methods=["POST"])
def getRecipeSummary():
    recipe_id = request.form.get("recipe_id", "")
    if not recipe_id.isascii() or not recipe_id.isdecimal() or len(recipe_id) > 12:
        return {"message": "Invalid recipe ID."}, 400
    try:
        data = api_get(f"/recipes/{recipe_id}/summary")
        summary = data.get("summary")
        if not isinstance(summary, str):
            raise RecipeAPIError("Unexpected recipe service response.")
        return {"recipe_summary": bleach.clean(summary,
                tags={"b", "strong", "i", "em", "p", "br", "a"},
                attributes={"a": ["href", "title"]},
                protocols={"https", "http"}, strip=True)}
    except RecipeAPIError as exc:
        return {"message": str(exc)}, exc.status


if __name__ == "__main__":
    app.run(debug=False)
