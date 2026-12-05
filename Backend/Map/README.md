# HeatGuard Map Services

`Map/` contains the shared LangChain search planner, Pydantic schemas, OSM services, Nominatim lookup, and an older standalone browser UI. The primary integrated API is `HeatGuard/api.py`; it imports these modules using the `Map.app` package namespace.

Run commands from the `Backend/` directory:

```bash
python -m pip install -r requirements-ai.txt
python -m Map.app.main
```

The standalone app serves its legacy browser UI at `http://127.0.0.1:3000` by default. The primary app is started separately with:

```bash
uvicorn HeatGuard.api:app --host 0.0.0.0 --port 8000
```

Copy `.env.example` to `.env` for local configuration. Groq is optional: if its key or LangChain integration is unavailable, search planning falls back to deterministic keyword rules. Coordinates are never sent to the LLM. See `../README.md` and `../PROJECT_ANALYSIS.md` for the full architecture, endpoint contracts, configuration, safety boundaries, and deployment notes.

Run Map tests from `Backend/`:

```bash
python -m unittest discover -s Map/tests -v
```
