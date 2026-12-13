"""Small synthetic dataset for offline demonstrations, not nutritional advice."""
import json
from pathlib import Path

FIXTURE = Path(__file__).resolve().parent / "demo_recipes.json"


def demo_get(path, params):
    with FIXTURE.open(encoding="utf-8") as file:
        recipes = json.load(file)
    if path == "/recipes/complexSearch":
        query = str(params.get("query", "")).casefold()
        diets = {s.strip().casefold() for s in str(params.get("diet", "")).split(",") if s.strip()}
        excluded = {s.strip().casefold() for s in str(params.get("intolerances", "")).split(",") if s.strip()}
        matches = [
            r for r in recipes
            if query in (r["title"] + " " + r["summary"]).casefold()
            and diets.issubset(r["diets"])
            and not excluded.intersection(r["allergens"])
        ]
        offset, number = int(params.get("offset", 0)), int(params.get("number", 3))
        return {"results": [{"id": r["id"], "title": r["title"]} for r in matches[offset:offset + number]],
                "totalResults": len(matches), "number": number, "offset": offset}
    for r in recipes:
        if path == f'/recipes/{r["id"]}/summary':
            return {"summary": r["summary"]}
    raise LookupError("No demo recipe matches this ID.")
