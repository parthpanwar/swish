"""NBA Stats transport built on ``nba_api``'s HTTP layer.

We use nba_api's own request construction (its default headers and parameter handling) rather
than writing our own, and wrap it in SWISH's fetcher for rate limits, retries and block detection.
"""

from __future__ import annotations

from typing import Any

import requests
from nba_api.stats.library.http import NBAStatsHTTP

from swish.ingest.transport import RequestSpec, TransportError, TransportResponse


def endpoint_request(endpoint_cls: Any, **kwargs: Any) -> tuple[str, dict[str, Any]]:
    """Resolve an nba_api endpoint class plus kwargs into (endpoint, full parameter dict),
    including every default nba_api would send, without making a request."""
    instance = endpoint_cls(get_request=False, **kwargs)
    return str(endpoint_cls.endpoint), dict(instance.parameters)


class NbaApiTransport:
    def __init__(self, http: NBAStatsHTTP | None = None) -> None:
        self.http = http or NBAStatsHTTP()

    def send(self, spec: RequestSpec, timeout: float) -> TransportResponse:
        try:
            resp = self.http.send_api_request(
                endpoint=spec.endpoint, parameters=dict(spec.params), timeout=timeout
            )
        except (requests.Timeout, requests.ConnectionError) as exc:
            raise TransportError(f"{type(exc).__name__}: {exc}", retryable=True) from exc
        except requests.RequestException as exc:
            raise TransportError(f"{type(exc).__name__}: {exc}", retryable=False) from exc
        status = resp._status_code if resp._status_code is not None else 0
        return TransportResponse(int(status), resp.get_response().encode("utf-8"), resp.get_url())


class NbaStaticTransport:
    """Static JSON files on stats.nba.com outside the ``/stats`` API (e.g. the player-movement
    feed), fetched with nba_api's own default headers. Endpoint = the path after the host."""

    BASE = "https://stats.nba.com/"

    def send(self, spec: RequestSpec, timeout: float) -> TransportResponse:
        url = self.BASE + spec.endpoint.lstrip("/")
        try:
            resp = requests.get(url, headers=NBAStatsHTTP.headers, timeout=timeout)
        except (requests.Timeout, requests.ConnectionError) as exc:
            raise TransportError(f"{type(exc).__name__}: {exc}", retryable=True) from exc
        except requests.RequestException as exc:
            raise TransportError(f"{type(exc).__name__}: {exc}", retryable=False) from exc
        return TransportResponse(resp.status_code, resp.content, url)
