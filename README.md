# Recipe Recommender System

Undergraduate Computer Science final-year project: a Python/Flask application that searches for recipes using the Spoonacular API and user-provided dietary preferences and restrictions.

## Technology

- Python and Flask
- Spoonacular REST API
- JSON configuration for dietary options
- HTML/CSS and Bootstrap (original front-end design)

## Local development

```bash
git clone https://github.com/alkabars/recipe-recommender.git
cd recipe-recommender
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Set `SPOONACULAR_API_KEY` in your local shell or hosting environment using your own API credential. Never commit the value. Then run `flask --app app run`.

The original UI and hosted demo have not been verified against this repository snapshot. The backend requires `templates/index.html` for the home page; restore the original template and associated assets if absent. The API endpoints can be exercised independently with mocked responses. A live Spoonacular account is required for real searches.

## Security and limitations

- Credentials are read from the environment, not embedded in source code or pagination links.
- Outbound calls use fixed Spoonacular endpoints, parameter encoding, timeouts and no redirects.
- Pagination inputs and recipe identifiers are validated; recipe summary HTML is sanitized.
- Debug mode is disabled by default when executing the script directly.
- This educational application does not guarantee allergen safety or medical suitability of recipes. Upstream API data may be incomplete.

This is an undergraduate software project, not a clinical nutrition tool or a research publication.
