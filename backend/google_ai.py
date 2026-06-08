import os
import json
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError


def _get_api_key():
    key = os.getenv("GOOGLE_AI_API_KEY")
    if not key:
        raise EnvironmentError("GOOGLE_AI_API_KEY is not set in environment")
    return key


def call_google_endpoint(url: str, body: dict, extra_headers: dict | None = None, timeout: int = 15) -> dict:
    """POST JSON to the given Google endpoint using the API key from env.

    This is a small, generic helper so you can call the Google AI / Gemini HTTP endpoints.
    It expects the caller to provide the correct `url` and request `body` for the model.
    """
    api_key = _get_api_key()
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    if extra_headers:
        headers.update(extra_headers)

    payload = json.dumps(body).encode("utf-8")
    req = Request(url, data=payload, headers=headers, method="POST")
    try:
        with urlopen(req, timeout=timeout) as resp:
            resp_bytes = resp.read()
            if not resp_bytes:
                return {"status": "ok", "result": None}
            return json.loads(resp_bytes.decode("utf-8"))
    except HTTPError as e:
        try:
            err_text = e.read().decode("utf-8")
        except Exception:
            err_text = str(e)
        return {"error": True, "status_code": e.code, "message": err_text}
    except URLError as e:
        return {"error": True, "message": str(e)}


def chat_generate(messages: list[dict], model: str = "gemini-1.5", temperature: float = 0.2) -> dict:
    """Convenience wrapper to call a Gemini-style `:generate` endpoint.

    - `messages` should be a list of message objects (e.g. {"role": "user", "content": "..."}).
    - The exact request/response format depends on the model/endpoint; adjust as needed.
    """
    # Construct a commonly used Gemini REST endpoint pattern. If your project uses a
    # different Google endpoint, pass that URL directly to `call_google_endpoint` instead.
    url = f"https://api.generativeai.google/v1/models/{model}:generate"
    # Minimal, adaptable request body — many Google GenAI endpoints support an "input" or
    # "messages" property. Keep both to be flexible for different models.
    body = {
        "messages": messages,
        "temperature": temperature,
    }
    return call_google_endpoint(url, body)
