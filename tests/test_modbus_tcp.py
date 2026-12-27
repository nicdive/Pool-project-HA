"""Unit tests for the minimal Modbus TCP codec."""

from __future__ import annotations

import importlib.util
import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = "pool_modbus_relays"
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
_modbus = _load_module(f"{PKG}.modbus_tcp", PKG_DIR / "modbus_tcp.py")


class TestModbusCodec(unittest.TestCase):
    def test_encode_read_coils(self) -> None:
        frame = _modbus.encode_read_bits(1, 1, _modbus.FUNC_READ_COILS, 0, 8)
        self.assertEqual(frame[:7], bytes([0, 1, 0, 0, 0, 6, 1]))
        self.assertEqual(frame[7:], bytes([0x01, 0x00, 0x00, 0x00, 0x08]))

    def test_encode_write_coil_on(self) -> None:
        frame = _modbus.encode_write_coil(2, 1, 3, True)
        self.assertEqual(frame[7:], bytes([0x05, 0x00, 0x03, 0xFF, 0x00]))

    def test_decode_bits(self) -> None:
        # MBAP + FC01, 1 data byte: coils 0 and 2 on (bits 0 and 2)
        payload = bytes([0, 1, 0, 0, 0, 4, 1, 0x01, 0x01, 0b00000101])
        bits = _modbus.decode_bit_response(payload, 0x01, 8)
        self.assertEqual(bits, [True, False, True, False, False, False, False, False])

    def test_decode_exception(self) -> None:
        payload = bytes([0, 1, 0, 0, 0, 3, 1, 0x81, 0x02])
        with self.assertRaises(_modbus.ModbusTcpError):
            _modbus.decode_bit_response(payload, 0x01, 8)

    def test_default_channels(self) -> None:
        channels = _modbus.default_channel_list(["Cascade", "Lumière"], 3)
        self.assertEqual(channels[0]["name"], "Cascade")
        self.assertEqual(channels[2]["name"], "Canal 3")
        self.assertEqual(channels[1]["channel"], 1)


if __name__ == "__main__":
    unittest.main()
