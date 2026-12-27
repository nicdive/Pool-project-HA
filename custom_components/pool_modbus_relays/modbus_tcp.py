"""Minimal Modbus TCP client (FC01/FC02/FC05) with no third-party dependency."""

from __future__ import annotations

import asyncio
import logging
import struct
from typing import Iterable

_LOGGER = logging.getLogger(__name__)

FUNC_READ_COILS = 0x01
FUNC_READ_DISCRETE_INPUTS = 0x02
FUNC_WRITE_SINGLE_COIL = 0x05

COIL_ON = 0xFF00
COIL_OFF = 0x0000


class ModbusTcpError(Exception):
    """Raised when a Modbus TCP transaction fails."""


def encode_read_bits(
    transaction_id: int,
    unit_id: int,
    function: int,
    address: int,
    count: int,
) -> bytes:
    """Build a Modbus TCP ADU for FC01 or FC02."""
    pdu = struct.pack(">BHH", function, address, count)
    return _wrap_mbap(transaction_id, unit_id, pdu)


def encode_write_coil(
    transaction_id: int,
    unit_id: int,
    address: int,
    on: bool,
) -> bytes:
    """Build a Modbus TCP ADU for FC05."""
    value = COIL_ON if on else COIL_OFF
    pdu = struct.pack(">BHH", FUNC_WRITE_SINGLE_COIL, address, value)
    return _wrap_mbap(transaction_id, unit_id, pdu)


def decode_bit_response(payload: bytes, expected_function: int, count: int) -> list[bool]:
    """Parse an FC01/FC02 TCP response into a list of booleans."""
    if len(payload) < 9:
        raise ModbusTcpError("Réponse Modbus trop courte")
    function = payload[7]
    if function & 0x80:
        code = payload[8] if len(payload) > 8 else -1
        raise ModbusTcpError(f"Exception Modbus {code} (fonction {expected_function})")
    if function != expected_function:
        raise ModbusTcpError(
            f"Fonction inattendue {function}, attendu {expected_function}"
        )
    byte_count = payload[8]
    data = payload[9 : 9 + byte_count]
    if len(data) < byte_count:
        raise ModbusTcpError("Données Modbus incomplètes")
    bits: list[bool] = []
    for index in range(count):
        bits.append(bool(data[index // 8] & (1 << (index % 8))))
    return bits


def decode_write_coil_response(payload: bytes, address: int, on: bool) -> None:
    """Validate an FC05 echo response."""
    if len(payload) < 12:
        raise ModbusTcpError("Réponse écriture coil trop courte")
    function = payload[7]
    if function & 0x80:
        code = payload[8] if len(payload) > 8 else -1
        raise ModbusTcpError(f"Exception Modbus {code} (écriture coil)")
    if function != FUNC_WRITE_SINGLE_COIL:
        raise ModbusTcpError(f"Fonction inattendue {function} pour FC05")
    resp_addr, resp_value = struct.unpack(">HH", payload[8:12])
    expected = COIL_ON if on else COIL_OFF
    if resp_addr != address or resp_value != expected:
        raise ModbusTcpError("Écho FC05 différent de la commande envoyée")


def _wrap_mbap(transaction_id: int, unit_id: int, pdu: bytes) -> bytes:
    length = 1 + len(pdu)
    return struct.pack(">HHHB", transaction_id & 0xFFFF, 0, length, unit_id) + pdu


class ModbusTcpClient:
    """Async Modbus TCP helper for a Waveshare-style relay board."""

    def __init__(
        self,
        host: str,
        port: int,
        unit_id: int,
        timeout: float = 5.0,
    ) -> None:
        self._host = host.strip()
        self._port = port
        self._unit_id = unit_id
        self._timeout = timeout
        self._tid = 0
        self._lock = asyncio.Lock()

    def _next_tid(self) -> int:
        self._tid = (self._tid + 1) & 0xFFFF
        if self._tid == 0:
            self._tid = 1
        return self._tid

    async def async_read_coils(self, address: int, count: int) -> list[bool]:
        request_fn = FUNC_READ_COILS
        frame = encode_read_bits(
            self._next_tid(), self._unit_id, request_fn, address, count
        )
        payload = await self._transact(frame)
        return decode_bit_response(payload, request_fn, count)

    async def async_read_discrete_inputs(self, address: int, count: int) -> list[bool]:
        request_fn = FUNC_READ_DISCRETE_INPUTS
        frame = encode_read_bits(
            self._next_tid(), self._unit_id, request_fn, address, count
        )
        payload = await self._transact(frame)
        return decode_bit_response(payload, request_fn, count)

    async def async_write_coil(self, address: int, on: bool) -> None:
        frame = encode_write_coil(self._next_tid(), self._unit_id, address, on)
        payload = await self._transact(frame)
        decode_write_coil_response(payload, address, on)

    async def async_ping(self) -> bool:
        """Return True if the board answers a coil read."""
        try:
            await self.async_read_coils(0, 1)
            return True
        except (ModbusTcpError, OSError, TimeoutError):
            return False

    async def _transact(self, request: bytes) -> bytes:
        async with self._lock:
            try:
                reader, writer = await asyncio.wait_for(
                    asyncio.open_connection(self._host, self._port),
                    timeout=self._timeout,
                )
            except (OSError, TimeoutError) as err:
                raise ModbusTcpError(
                    f"Connexion impossible à {self._host}:{self._port}"
                ) from err
            try:
                writer.write(request)
                await writer.drain()
                header = await asyncio.wait_for(reader.readexactly(6), self._timeout)
                length = struct.unpack(">H", header[4:6])[0]
                rest = await asyncio.wait_for(reader.readexactly(length), self._timeout)
                return header + rest
            except (OSError, TimeoutError, asyncio.IncompleteReadError) as err:
                raise ModbusTcpError("Échange Modbus TCP interrompu") from err
            finally:
                writer.close()
                try:
                    await writer.wait_closed()
                except OSError:
                    pass


def default_channel_list(names: Iterable[str], count: int) -> list[dict[str, object]]:
    """Build default named channels 0..count-1."""
    labels = list(names)
    channels: list[dict[str, object]] = []
    for index in range(count):
        label = labels[index] if index < len(labels) else f"Canal {index + 1}"
        channels.append({"channel": index, "name": label, "invert": False})
    return channels
