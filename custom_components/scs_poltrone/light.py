"""RGB light entity for chair LED / linked accessory radio."""

from __future__ import annotations

import logging

from bleak.exc import BleakError

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_RGB_COLOR,
    ColorMode,
    LightEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import SCSPoltroneConfigEntry
from .ble import SCSPoltroneClient
from .const import (
    CTRL_RGB_APPLY,
    CTRL_RGB_FOLLOWUP,
    CTRL_RGB_POWER,
    CTRL_RGB_POWER_ALT,
    CTRL_RGB_SET,
    CTRL_RGB_SIMPLE_OFF,
    CTRL_RGB_SIMPLE_ON,
)
from .device import SCSPoltroneDevice
from .entity import SCSPoltroneEntity
from .protocol import pack_rgb_param

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SCSPoltroneConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up RGB light (targets primary + linked accessory when present)."""
    async_add_entities([SCSPoltroneRGBLight(entry.runtime_data)])


class SCSPoltroneRGBLight(SCSPoltroneEntity, LightEntity):
    """Chair RGB / LED.

    Poltrone keeps one GATT session for motors and RGB, so colour commands are
    sent to the primary chair radio. When a linked accessory MAC is configured,
    the same sequence is also sent there (covers split-radio setups).
    """

    _attr_name = "RGB"
    _attr_supported_color_modes = {ColorMode.RGB}
    _attr_color_mode = ColorMode.RGB

    def __init__(self, device: SCSPoltroneDevice) -> None:
        # Entity client handle is primary; turn_on/off may also use accessory.
        super().__init__(device, device.primary)
        self._attr_unique_id = f"{device.address}_rgb"
        self._attr_is_on = False
        self._attr_brightness = 128
        self._attr_rgb_color = (204, 204, 204)

    def _targets(self) -> list[SCSPoltroneClient]:
        clients = [self._device.primary]
        if self._device.accessory is not None:
            clients.append(self._device.accessory)
        return clients

    async def _send_all(self, commands: list[tuple[int, int]]) -> None:
        errors: list[str] = []
        for client in self._targets():
            try:
                await client.async_send_ctrls(commands, gap=0.12)
            except BleakError as err:
                _LOGGER.warning(
                    "RGB command failed on %s: %s", client.address, err
                )
                errors.append(f"{client.address}: {err}")
        if len(errors) == len(self._targets()):
            raise HomeAssistantError(
                "RGB command failed on all radios: " + "; ".join(errors)
            )

    async def async_turn_on(self, **kwargs) -> None:
        """Enable LED mode, set colour, apply — matching Poltrone NewRGBActivity."""
        if ATTR_RGB_COLOR in kwargs:
            self._attr_rgb_color = kwargs[ATTR_RGB_COLOR]
        if ATTR_BRIGHTNESS in kwargs:
            self._attr_brightness = kwargs[ATTR_BRIGHTNESS]

        rgb = self._attr_rgb_color or (204, 204, 204)
        brightness = self._attr_brightness or 128
        param = pack_rgb_param(rgb, brightness)

        # Sequence derived from sofa LED resume + NewRGBActivity colour apply:
        # 1) simple LED on (1281)
        # 2) enable RGB path (4133 / param 4162) as sofa UI does after RGB screen
        # 3) set colour (4162)
        # 4) apply colour (4163)
        # 5) follow-up (4133 / param 4163) as NewRGBActivity.s3()
        commands = [
            (CTRL_RGB_SIMPLE_ON, 0),
            (CTRL_RGB_FOLLOWUP, CTRL_RGB_SET),
            (CTRL_RGB_SET, param),
            (CTRL_RGB_APPLY, param),
            (CTRL_RGB_FOLLOWUP, CTRL_RGB_APPLY),
        ]
        await self._send_all(commands)

        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        """Turn RGB / LED off."""
        commands = [
            (CTRL_RGB_APPLY, 0),
            (CTRL_RGB_SIMPLE_OFF, 0),
            (CTRL_RGB_POWER, 0),
            (CTRL_RGB_POWER_ALT, 0),
        ]
        await self._send_all(commands)

        self._attr_is_on = False
        self.async_write_ha_state()
