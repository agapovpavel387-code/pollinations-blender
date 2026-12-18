"""HTTP access to the Pollinations API, standard library only.

Blender ships its own Python, so the add-on avoids third-party packages: the
whole client is urllib plus json.
"""

import json
import urllib.error
import urllib.parse
import urllib.request

IMAGE_URL = "https://gen.pollinations.ai/image"
MODELS_URL = "https://gen.pollinations.ai/image/models"
ENTER_URL = "https://enter.pollinations.ai"
USER_AGENT = "pollinations-blender/0.1.0"


class PolliError(Exception):
    """An error with a message the panel can show as-is."""

    def __init__(self, message, status=None, payload=None):
        super().__init__(message)
        self.message = message
        self.status = status
        self.payload = payload or {}


def _describe(status, payload):
    if status == 401:
        return "Sign in again: the key expired or was revoked."
    if status == 402:
        return "Not enough balance for this request. Top up Pollen or pick a cheaper model."
    if status == 403:
        return "This key is not allowed to use that model."
    if status == 429:
        return "Pollinations is rate limiting this account. Wait a minute and retry."
    detail = ""
    if payload:
        error = payload.get("error")
        detail = error if isinstance(error, str) else json.dumps(payload)[:300]
    if status == 400:
        return f"Pollinations rejected the request. {detail}".strip()
    return f"Pollinations returned HTTP {status}. {detail}".strip()


def _request(url, data=None, headers=None, timeout=60):
    request = urllib.request.Request(
        url,
        data=data,
        headers={"User-Agent": USER_AGENT, **(headers or {})},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read(), dict(response.headers)
    except urllib.error.HTTPError as error:
        raw = error.read()
        payload = {}
        try:
            payload = json.loads(raw.decode("utf-8", "replace")) if raw else {}
        except ValueError:
            payload = {}
        if not isinstance(payload, dict):
            payload = {"error": str(payload)[:300]}
        raise PolliError(_describe(error.code, payload), error.code, payload) from None
    except urllib.error.URLError as error:
        raise PolliError(f"Network error: {error.reason}") from None
    except OSError as error:
        raise PolliError(f"Network error: {error}") from None


def build_image_url(prompt, model=None, width=None, height=None, seed=None):
    """The image endpoint takes the prompt in the path: /image/<prompt>?model=..."""
    params = {}
    if model:
        params["model"] = model
    if width:
        params["width"] = int(width)
    if height:
        params["height"] = int(height)
    if seed is not None and seed >= 0:
        params["seed"] = int(seed)
    query = urllib.parse.urlencode(params)
    path = urllib.parse.quote(prompt.strip(), safe="")
    return f"{IMAGE_URL}/{path}" + (f"?{query}" if query else "")


def generate_image(api_key, prompt, model=None, width=None, height=None, seed=None, timeout=240):
    """Return the raw image bytes. Blocking: call it from polli.runner."""
    if not prompt or not prompt.strip():
        raise PolliError("Write a prompt first.")
    if not api_key:
        raise PolliError("Sign in to Pollinations first.")
    url = build_image_url(prompt, model=model, width=width, height=height, seed=seed)
    body, _ = _request(
        url,
        headers={"Authorization": f"Bearer {api_key}", "Accept": "image/*"},
        timeout=timeout,
    )
    if not body:
        raise PolliError("Pollinations returned an empty image.")
    return body


def fetch_models(timeout=30):
    """Image models the account can use, cheapest first."""
    body, _ = _request(MODELS_URL, timeout=timeout)
    try:
        raw = json.loads(body.decode("utf-8"))
    except ValueError:
        raise PolliError("Could not read the model list.") from None
    models = []
    for model in raw:
        if not isinstance(model, dict) or not model.get("name"):
            continue
        price = model.get("pricing") or {}
        cost = price.get("completionImageTokens") or price.get("promptImageTokens")
        try:
            cost = float(cost) if cost is not None else None
        except (TypeError, ValueError):
            cost = None
        models.append(
            {
                "name": model["name"],
                "title": model.get("title") or model["name"],
                "cost": cost,
                "paid_only": bool(model.get("paid_only")),
            }
        )
    models.sort(key=lambda item: (item["cost"] is None, item["cost"] or 0.0))
    return models


def userinfo(api_key, timeout=30):
    body, _ = _request(
        f"{ENTER_URL}/api/device/userinfo",
        headers={"Authorization": f"Bearer {api_key}"},
        timeout=timeout,
    )
    try:
        return json.loads(body.decode("utf-8"))
    except ValueError:
        return {}
