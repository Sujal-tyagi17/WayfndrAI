# Environment & Credentials — WayfndrAI

This file explains how to provide secrets and environment variables for local development.

1) Create a `.env` file (do not commit it). You can copy the example:

   - Copy `.env.example` to `.env` and fill in your values.

2) Available variables (in `.env.example`):

- `GOOGLE_AI_API_KEY` — API key for Google AI / Gemini (optional). Used by `/chat/google`.
- `NOMINATIM_USER_AGENT` — Recommended user-agent string for Nominatim geocoding requests.
- `OPENMETEO_BASE_URL` — Override Open-Meteo base URL if needed.
- `PRICE_PER_KM_USD` / `FLIGHT_BASE_USD` — Flight estimator tuning (USD).

3) Loading the `.env` file (local dev)

- The project includes a small helper at `backend/load_env.py` that loads `.env` into the environment.
- To use it before starting the FastAPI server, either:

  - Option A: source the variables in your shell (PowerShell):

    ```powershell
    $Env:GOOGLE_AI_API_KEY = 'your_key_here'
    uvicorn backend.app:app --reload --host 127.0.0.1 --port 8000
    ```

  - Option B: run the loader as a small step in Python before importing modules that read env vars:

    ```python
    from backend.load_env import load_dotenv
    load_dotenv()
    from backend.app import app
    # start server
    ```

4) Security notes

- Never commit secrets to source control. Use environment variables or a secrets manager in production.
- For CI / deploy, set environment variables securely in the host or CI provider.
