"""Sign-in with the Pollinations device flow.

A desktop app cannot receive an OAuth redirect, so the artist approves the
request in their browser and the add-on polls for the key. Pollinations returns
a scoped `sk_...` key with the budget and lifetime the artist approved.
"""

import json
import time

from . import api

DEVICE_CODE_URL = f"{api.ENTER_URL}/api/device/code"
DEVICE_TOKEN_URL = f"{api.ENTER_URL}/api/device/token"


def _post_json(url, payload, timeout=30):
    body, _ = api._request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        timeout=timeout,
    )
    return json.loads(body.decode("utf-8"))


def start(app_key=None, scope="profile usage", budget=None, expiry=None, timeout=30):
    """Ask Pollinations for a device code. Returns the server's JSON."""
    payload = {}
    if app_key:
        payload["client_id"] = app_key
    if scope:
        payload["scope"] = scope
    if budget:
        payload["budget"] = int(budget)
    if expiry:
        payload["expiry"] = int(expiry)
    try:
        data = _post_json(DEVICE_CODE_URL, payload, timeout=timeout)
    except api.PolliError as error:
        raise api.PolliError(
            "Pollinations refused the sign-in request. "
            + error.message,
            error.status,
        ) from None
    if not data.get("device_code") or not data.get("verification_uri_complete"):
        raise api.PolliError("Pollinations returned an unexpected sign-in response.")
    return data


def wait_for_key(device_code, interval=5, expires_in=1800):
    """Poll until the artist approves or the code expires. Blocking: use a worker."""
    interval = max(1, int(interval))
    deadline = time.time() + int(expires_in)
    while time.time() < deadline:
        time.sleep(interval)
        try:
            data = _post_json(DEVICE_TOKEN_URL, {"device_code": device_code})
        except api.PolliError as error:
            pending = error.payload.get("error") if isinstance(error.payload, dict) else None
            if pending in {"authorization_pending", "slow_down"}:
                if pending == "slow_down":
                    interval += 1
                continue
            if pending == "access_denied":
                raise api.PolliError("Sign-in was denied in the browser.") from None
            if pending == "expired_token":
                raise api.PolliError("The sign-in code expired. Start again.") from None
            raise
        key = data.get("access_token")
        if key:
            return key
    raise api.PolliError("Sign-in timed out. Start again.")
