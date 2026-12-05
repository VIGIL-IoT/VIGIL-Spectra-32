"""Bounded local API client tests for the Streamlit Gateway view."""

from __future__ import annotations

from email.message import Message
from io import BytesIO
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from services.gateway_client import GatewayUnavailable, fetch_gateway_snapshot


def snapshot_bytes() -> bytes:
    return json.dumps(
        {
            "status": "ok",
            "source": "local-software-gateway",
            "generated_at": "2026-12-05T00:00:00.000+00:00",
            "devices": [],
            "telemetry": [],
            "alerts": [],
        }
    ).encode("utf-8")


class FakeResponse(BytesIO):
    status = 200

    def __init__(self, body: bytes, content_type: str = "application/json") -> None:
        super().__init__(body)
        self.headers = Message()
        self.headers["Content-Type"] = content_type

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()


class GatewayClientTests(unittest.TestCase):
    def test_fetches_and_validates_snapshot_with_short_timeout(self) -> None:
        with patch("services.gateway_client.urlopen", return_value=FakeResponse(snapshot_bytes())) as open_url:
            value = fetch_gateway_snapshot(timeout_seconds=0.25, limit=25)

        self.assertEqual(value["source"], "local-software-gateway")
        self.assertEqual(value["devices"], [])
        self.assertEqual(open_url.call_args.kwargs["timeout"], 0.25)
        self.assertIn("limit=25", open_url.call_args.args[0].full_url)

    def test_reports_transport_and_http_errors_as_unavailable(self) -> None:
        with patch("services.gateway_client.urlopen", side_effect=TimeoutError("timeout")):
            with self.assertRaises(GatewayUnavailable):
                fetch_gateway_snapshot()

        response = HTTPError(
            "http://127.0.0.1:8090/api/v1/snapshot",
            503,
            "unavailable",
            Message(),
            BytesIO(b"{}"),
        )
        with patch("services.gateway_client.urlopen", side_effect=response):
            with self.assertRaises(GatewayUnavailable):
                fetch_gateway_snapshot()
        self.assertIsNotNone(response.fp)
        self.assertTrue(response.fp.closed)

    def test_rejects_non_json_malformed_and_oversized_responses(self) -> None:
        invalid_responses = (
            FakeResponse(b"not-json"),
            FakeResponse(snapshot_bytes(), "text/plain"),
            FakeResponse(b"x" * (2_500_001)),
        )
        for response in invalid_responses:
            with self.subTest(content_type=response.headers.get_content_type(), size=len(response.getvalue())):
                with patch("services.gateway_client.urlopen", return_value=response):
                    with self.assertRaises(GatewayUnavailable):
                        fetch_gateway_snapshot()

    def test_rejects_invalid_limits_and_timeouts_without_network_access(self) -> None:
        with patch("services.gateway_client.urlopen") as open_url:
            for kwargs in ({"limit": 0}, {"limit": 501}, {"timeout_seconds": 0}):
                with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                    fetch_gateway_snapshot(**kwargs)
            open_url.assert_not_called()


if __name__ == "__main__":
    unittest.main()
