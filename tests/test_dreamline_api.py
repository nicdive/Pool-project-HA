"""Unit tests for the Dreamline HTTP client (no Home Assistant required)."""

from __future__ import annotations

import asyncio
import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import MagicMock

ROOT = Path(__file__).resolve().parents[1]
PKG = "pool_http_actuators"
PKG_DIR = ROOT / "custom_components" / PKG


def _load_module(fullname: str, path: Path):
    spec = importlib.util.spec_from_file_location(fullname, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[fullname] = module
    spec.loader.exec_module(module)
    return module


_pkg = types.ModuleType(PKG)
_pkg.__path__ = [str(PKG_DIR)]
sys.modules[PKG] = _pkg
_load_module(f"{PKG}.const", PKG_DIR / "const.py")
_api = _load_module(f"{PKG}.dreamline_api", PKG_DIR / "dreamline_api.py")
DreamlineApi = _api.DreamlineApi
DreamlineApiError = _api.DreamlineApiError


class FakeResponse:
    def __init__(self, status: int = 200, body: dict | None = None) -> None:
        self.status = status
        self._body = body or {"linked": True, "model": "dreamline"}

    async def json(self, content_type=None) -> dict:
        return self._body

    async def __aenter__(self) -> FakeResponse:
        return self

    async def __aexit__(self, *args: object) -> None:
        return None


class TestDreamlineApi(unittest.TestCase):
    def test_base_url(self) -> None:
        api = DreamlineApi(MagicMock(), "192.168.1.40", 80)
        self.assertEqual(api.base_url, "http://192.168.1.40")
        api_port = DreamlineApi(MagicMock(), "192.168.1.40", 8080)
        self.assertEqual(api_port.base_url, "http://192.168.1.40:8080")

    def test_status_sends_token(self) -> None:
        session = MagicMock()
        session.request = MagicMock(return_value=FakeResponse())
        api = DreamlineApi(session, "192.168.1.40", 80, "secret")

        async def _run() -> dict:
            return await api.async_status()

        data = asyncio.run(_run())
        self.assertTrue(data["linked"])
        kwargs = session.request.call_args.kwargs
        self.assertEqual(kwargs["headers"]["X-Api-Key"], "secret")
        self.assertEqual(session.request.call_args.args[1], "http://192.168.1.40/api/status")

    def test_command_error(self) -> None:
        session = MagicMock()
        session.request = MagicMock(
            return_value=FakeResponse(403, {"error": "commands_disabled"})
        )
        api = DreamlineApi(session, "192.168.1.40", 80)

        async def _run() -> None:
            await api.async_command({"on": True})

        with self.assertRaises(DreamlineApiError) as raised:
            asyncio.run(_run())
        self.assertIn("commands_disabled", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
