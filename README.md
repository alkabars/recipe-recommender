# Recipe Recommender

A Python/Flask undergraduate Computer Science final-year project from the University of Roehampton (2024), revisited in December 2026 to improve secure API integration, reproducibility and usability.

## What it does

Searches recipes by text and dietary preferences, displays paginated results and retrieves recipe summaries. The original project used the Spoonacular REST API. The updated application also supports a small, deterministic offline demonstration.

## Run locally

```bash
git clone https://github.com/alkabars/recipe-recommender.git
cd recipe-recommender
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m flask --app app run
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. Open http://127.0.0.1:5000 in your browser.

Without an API key the application uses a **clearly labelled fictional demo dataset**, requiring no live network requests. Try a search for "chickpeas", select Vegan, or submit an empty search and load more results. To use live data, set `SPOONACULAR_API_KEY` in your shell or hosting environment, then start the application. Never commit the key. Set `RECIPE_DEMO_MODE=1` to force demo mode even when a key exists.

## Automated tests

```bash
python -m unittest discover -s tests -v
```

The suite covers search, filters, pagination, invalid inputs, fixed API destinations, timeout handling, HTML sanitization and credential handling. Live requests are mocked. The suite does not establish that the upstream API or a hosted deployment is operational.

## Structure

- `app.py`: Flask routes, external API boundary and validation.
- `demo_data.py` and `demo_recipes.json`: deterministic local demonstration.
- `templates/index.html` and `static/`: replacement accessible-oriented interface.
- `tests/test_app.py`: offline integration and regression tests.

## Security and limitations

- Credentials stay server-side and are omitted from pagination URLs.
- Outbound requests use fixed endpoints, encoded parameters, timeouts and disabled redirects.
- User-provided pagination links are parsed and validated, never fetched directly.
- Debug mode is disabled when running the script directly.
- Recipe summary HTML is sanitized; the browser renders summaries as text.
- Fictional demo entries and filter labels are not medically validated; no allergen-safety or clinical nutrition claims are made.
- Live searches depend on an external service and its quota. Live API compatibility and production deployment have not been verified.

## Project history and contribution

The original undergraduate project integrated a Flask backend with Spoonacular. The original frontend was not available at the expected path in the repository. In December 2026, a replacement interface, offline fixtures, security refactoring, tests and documentation were added with AI assistance. These additions are not represented as original 2024 coursework or independent scientific research. The demo is an educational software engineering project, not a research publication.
