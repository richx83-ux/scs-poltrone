"""RGB light entity — linked accessory first, primary fallback."""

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
    CTRL_RGB_SET,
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
    """Set up RGB light on the chair device."""
    async_add_entities([SCSPoltroneRGBLight(entry.runtime_data)])


class SCSPoltroneRGBLight(SCSPoltroneEntity, LightEntity):
    """Chair RGB / LED.

    Sequence matches Poltrone ``NewRGBActivity`` (non-model-5002):
    enable (4133/4162) → set (4162) → apply (4163) → follow-up (4133/4163).

    Target order: linked accessory first (when set), then primary fallback.
    First successful write wins — unreachable accessory no longer fails the light.
    """

    _attr_name = "RGB"
    _attr_supported_color_modes = {ColorMode.RGB}
    _attr_color_mode = ColorMode.RGB

    def __init__(self, device: SCSPoltroneDevice) -> None:
        client = device.accessory or device.primary
        super().__init__(device, client)
        self._attr_unique_id = f"{device.address}_rgb"
        self._attr_is_on = False
        self._attr_brightness = 200
        self._attr_rgb_color = (0, 0, 204)

    def _targets(self) -> list[SCSPoltroneClient]:
        targets: list[SCSPoltroneClient] = []
        if self._device.accessory is not None:
            targets.append(self._device.accessory)
        targets.append(self._device.primary)
        return targets

    async def _send(self, commands: list[tuple[int, int]]) -> None:
        errors: list[str] = []
        for client in self._targets():
            try:
                await client.async_send_ctrls(commands, gap=0.12)
                _LOGGER.debug("RGB ok on %s", client.address)
                return
            except BleakError as err:
                _LOGGER.warning("RGB failed on %s: %s", client.address, err)
                errors.append(f"{client.address}: {err}")
        raise HomeAssistantError(
            "RGB command failed on all radios: " + "; ".join(errors)
        )

    async def async_turn_on(self, **kwargs) -> None:
        """Power on / set colour using the Poltrone LED path."""
        if ATTR_RGB_COLOR in kwargs:
            self._attr_rgb_color = kwargs[ATTR_RGB_COLOR]
        if ATTR_BRIGHTNESS in kwargs:
            self._attr_brightness = kwargs[ATTR_BRIGHTNESS]

        rgb = self._attr_rgb_color or (0, 0, 204)
        brightness = self._attr_brightness or 200
        param = pack_rgb_param(rgb, brightness)

        await self._send(
            [
                (CTRL_RGB_FOLLOWUP, CTRL_RGB_SET),
                (CTRL_RGB_SET, param),
                (CTRL_RGB_APPLY, param),
                (CTRL_RGB_FOLLOWUP, CTRL_RGB_APPLY),
            ]
        )

        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        """Power off using Poltrone LED apply=0 + follow-up."""
        await self._send(
            [
                (CTRL_RGB_APPLY, 0),
                (CTRL_RGB_FOLLOWUP, CTRL_RGB_APPLY),
            ]
        )

        self._attr_is_on = False
        self.async_write_ha_state()
