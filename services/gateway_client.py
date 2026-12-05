"""Small bounded HTTP client used by the local Streamlit Gateway view."""

from __future__ import annotations

import json
import math
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


GATEWAY_URL = "http://127.0.0.1:8090"
MAX_SNAPSHOT_BYTES = 2_500_000
MAX_API_LIMIT = 500


class GatewayUnavailable(RuntimeError):
    """Raised when the local gateway cannot provide a valid snapshot."""


def fetch_gateway_snapshot(
    *,
    timeout_seconds: float = 1.0,
    limit: int = 100,
) -> dict[str, object]:
    if (
        isinstance(timeout_seconds, bool)
        or not isinstance(timeout_seconds, (int, float))
        or not math.isfinite(timeout_seconds)
        or not 0 < timeout_seconds <= 3
    ):
        raise ValueError("timeout_seconds must be finite and between 0 and 3")
    if type(limit) is not int or not 1 <= limit <= MAX_API_LIMIT:
        raise ValueError(f"limit must be between 1 and {MAX_API_LIMIT}")

    request = Request(
        f"{GATEWAY_URL}/api/v1/snapshot?limit={limit}",
        headers={"Accept": "application/json"},
    )
    try:
        with urlopen(request, timeout=timeout_seconds) as response:
            if response.status != 200:
                raise GatewayUnavailable("Local gateway returned an unsuccessful response")
            if response.headers.get_content_type() != "application/json":
                raise GatewayUnavailable("Local gateway returned an unexpected content type")
            body = response.read(MAX_SNAPSHOT_BYTES + 1)
    except HTTPError as exc:
        exc.close()
        raise GatewayUnavailable("Local gateway is unavailable or returned an error") from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise GatewayUnavailable("Local gateway is unavailable") from exc

    if len(body) > MAX_SNAPSHOT_BYTES:
        raise GatewayUnavailable("Local gateway response exceeded the configured size limit")
    try:
        snapshot = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise GatewayUnavailable("Local gateway returned malformed JSON") from exc
    if (
        not isinstance(snapshot, dict)
        or snapshot.get("status") != "ok"
        or snapshot.get("source") != "local-software-gateway"
        or any(not isinstance(snapshot.get(key), list) for key in ("devices", "telemetry", "alerts"))
    ):
        raise GatewayUnavailable("Local gateway response did not match the dashboard contract")
    return snapshot
