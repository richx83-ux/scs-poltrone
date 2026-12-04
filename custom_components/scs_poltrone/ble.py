"""BLE client for SCS Poltrone sofas."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from typing import Any

from bleak.backends.device import BLEDevice
from bleak.exc import BleakError
from bleak_retry_connector import BleakClientWithServiceCache, establish_connection

from homeassistant.components import bluetooth
from homeassistant.core import HomeAssistant

from .const import (
    CMD_TYPE_CONTROL,
    CONNECTION_TIMEOUT,
    NOTIFY_CHAR_UUID,
    WRITE_CHAR_UUID,
)
from .protocol import encode_control, encode_handshake

_LOGGER = logging.getLogger(__name__)


class SCSPoltroneClient:
    """Send Poltrone control frames over GATT (local adapter or BT proxy)."""

    def __init__(self, hass: HomeAssistant, address: str, name: str | None = None) -> None:
        self.hass = hass
        self.address = address.upper()
        self.name = name or address
        self._seq = 1
        self._lock = asyncio.Lock()

    def _next_seq(self) -> int:
        self._seq = (self._seq + 1) & 0xFF
        if self._seq == 0:
            self._seq = 1
        return self._seq

    def _ble_device(self) -> BLEDevice:
        device = bluetooth.async_ble_device_from_address(
            self.hass, self.address, connectable=True
        )
        if device is None:
            raise BleakError(
                f"No connectable advertisement for {self.address}. "
                "Ensure an active Bluetooth adapter or ESPHome Bluetooth Proxy "
                "can reach the sofa, and that the phone app is disconnected."
            )
        return device

    async def _with_client(
        self,
        action: Callable[[BleakClientWithServiceCache], Any],
        notify_callback: Callable[[bytes], None] | None = None,
    ) -> Any:
        """Open a short-lived GATT connection, run action, disconnect."""
        async with self._lock:
            ble_device = self._ble_device()
            client = await establish_connection(
                BleakClientWithServiceCache,
                ble_device,
                self.name,
                max_attempts=3,
                timeout=CONNECTION_TIMEOUT,
            )
            try:
                # Enable notifications like the vendor app (best-effort).
                try:
                    def _notify_handler(_: Any, payload: bytearray) -> None:
                        if notify_callback is not None:
                            notify_callback(bytes(payload))

                    await client.start_notify(NOTIFY_CHAR_UUID, _notify_handler)
                except BleakError as err:
                    _LOGGER.debug("%s: notify enable skipped: %s", self.address, err)

                # Handshake pair used by Poltrone before commands.
                await client.write_gatt_char(
                    WRITE_CHAR_UUID,
                    encode_handshake(self._next_seq()),
                    response=False,
                )
                await asyncio.sleep(0.12)
                await client.write_gatt_char(
                    WRITE_CHAR_UUID,
                    encode_handshake(self._next_seq()),
                    response=False,
                )
                await asyncio.sleep(0.2)
                return await action(client)
            finally:
                try:
                    await client.disconnect()
                except BleakError:
                    pass

    async def async_send_ctrl(
        self,
        ctrl: int,
        param: int = 0,
        notify_callback: Callable[[bytes], None] | None = None,
    ) -> None:
        """Write a single control command (optional 32-bit param)."""

        async def _write(client: BleakClientWithServiceCache) -> None:
            payload = encode_control(self._next_seq(), ctrl, param)
            _LOGGER.debug("%s: write %s", self.address, payload.hex())
            await client.write_gatt_char(WRITE_CHAR_UUID, payload, response=False)

        await self._with_client(_write, notify_callback=notify_callback)

    async def async_send_ctrls(
        self,
        commands: list[tuple[int, int]],
        gap: float = 0.1,
        cmd_type: int = CMD_TYPE_CONTROL,
        notify_callback: Callable[[bytes], None] | None = None,
    ) -> None:
        """Write several control commands on one connection."""

        async def _write(client: BleakClientWithServiceCache) -> None:
            for index, (ctrl, param) in enumerate(commands):
                payload = encode_control(self._next_seq(), ctrl, param, cmd_type=cmd_type)
                _LOGGER.debug(
                    "%s: write type=%s %s", self.address, cmd_type, payload.hex()
                )
                await client.write_gatt_char(WRITE_CHAR_UUID, payload, response=False)
                if gap and index < len(commands) - 1:
                    await asyncio.sleep(gap)

        await self._with_client(_write, notify_callback=notify_callback)

    async def async_pulse(
        self,
        ctrl: int,
        seconds: float,
        stop_ctrl: int,
        notify_callback: Callable[[bytes], None] | None = None,
    ) -> None:
        """Start a motor command, wait, then send stop."""

        async def _pulse(client: BleakClientWithServiceCache) -> None:
            start = encode_control(self._next_seq(), ctrl)
            stop = encode_control(self._next_seq(), stop_ctrl)
            _LOGGER.debug("%s: pulse start %s for %.2fs", self.address, start.hex(), seconds)
            await client.write_gatt_char(WRITE_CHAR_UUID, start, response=False)
            await asyncio.sleep(seconds)
            _LOGGER.debug("%s: pulse stop %s", self.address, stop.hex())
            await client.write_gatt_char(WRITE_CHAR_UUID, stop, response=False)
            await asyncio.sleep(0.04)
            await client.write_gatt_char(
                WRITE_CHAR_UUID,
                encode_control(self._next_seq(), stop_ctrl),
                response=False,
            )

        await self._with_client(_pulse, notify_callback=notify_callback)
