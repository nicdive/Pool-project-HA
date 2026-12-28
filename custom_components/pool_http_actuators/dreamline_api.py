"""HTTP client for the Dreamline ESP bridge."""

from __future__ import annotations

import logging
from typing import Any

from aiohttp import ClientError, ClientSession, ClientTimeout

from .const import DREAMLINE_TIMEOUT

_LOGGER = logging.getLogger(__name__)


class DreamlineApiError(Exception):
    """Raised when the bridge rejects or does not answer a request."""


class DreamlineApi:
    """Talk to the local firmware API."""

    def __init__(
        self,
        session: ClientSession,
        host: str,
        port: int,
        api_token: str = "",
    ) -> None:
        self._session = session
        self._host = host.strip()
        self._port = port
        self._token = api_token.strip()
        self._timeout = ClientTimeout(total=DREAMLINE_TIMEOUT)

    @property
    def base_url(self) -> str:
        if self._port == 80:
            return f"http://{self._host}"
        return f"http://{self._host}:{self._port}"

    def _headers(self) -> dict[str, str]:
        if not self._token:
            return {}
        return {"X-Api-Key": self._token}

    async def async_status(self) -> dict[str, Any]:
        return await self._request("GET", "/api/status")

    async def async_command(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._request("POST", "/api/command", payload)

    async def _request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        try:
            async with self._session.request(
                method,
                url,
                json=payload,
                headers=self._headers(),
                timeout=self._timeout,
            ) as response:
                body = await response.json(content_type=None)
                if response.status >= 400:
                    detail = ""
                    if isinstance(body, dict):
                        detail = str(body.get("error", ""))
                    raise DreamlineApiError(
                        f"HTTP {response.status} for {url}"
                        + (f": {detail}" if detail else "")
                    )
                if not isinstance(body, dict):
                    raise DreamlineApiError(f"Unexpected response from {url}")
                return body
        except TimeoutError as err:
            raise DreamlineApiError(f"Timeout calling {url}") from err
        except ClientError as err:
            raise DreamlineApiError(f"Request failed for {url}: {err}") from err
