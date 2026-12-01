"""RGB light entity for a linked accessory radio."""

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
from .const import (
    CTRL_RGB_APPLY,
    CTRL_RGB_FOLLOWUP,
    CTRL_RGB_POWER,
    CTRL_RGB_POWER_ALT,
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
    """Set up RGB light only when a linked accessory MAC is configured."""
    device = entry.runtime_data
    if device.accessory is None:
        return
    async_add_entities([SCSPoltroneRGBLight(device)])


class SCSPoltroneRGBLight(SCSPoltroneEntity, LightEntity):
    """Chair RGB / LED controlled via the linked accessory MAC."""

    _attr_name = "RGB"
    _attr_supported_color_modes = {ColorMode.RGB}
    _attr_color_mode = ColorMode.RGB

    def __init__(self, device: SCSPoltroneDevice) -> None:
        assert device.accessory is not None
        super().__init__(device, device.accessory)
        self._attr_unique_id = f"{device.address}_rgb"
        self._attr_is_on = False
        self._attr_brightness = 128
        self._attr_rgb_color = (204, 204, 204)

    async def async_turn_on(self, **kwargs) -> None:
        """Set colour/brightness on the accessory radio and apply."""
        if ATTR_RGB_COLOR in kwargs:
            self._attr_rgb_color = kwargs[ATTR_RGB_COLOR]
        if ATTR_BRIGHTNESS in kwargs:
            self._attr_brightness = kwargs[ATTR_BRIGHTNESS]

        rgb = self._attr_rgb_color or (204, 204, 204)
        brightness = self._attr_brightness or 128
        param = pack_rgb_param(rgb, brightness)

        try:
            await self._client.async_send_ctrls(
                [
                    (CTRL_RGB_SET, param),
                    (CTRL_RGB_APPLY, param),
                    (CTRL_RGB_FOLLOWUP, CTRL_RGB_APPLY),
                ],
                gap=0.1,
            )
        except BleakError as err:
            raise HomeAssistantError(f"Failed to set RGB: {err}") from err

        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        """Turn RGB off on the accessory radio."""
        try:
            await self._client.async_send_ctrls(
                [
                    (CTRL_RGB_APPLY, 0),
                    (CTRL_RGB_POWER, 0),
                    (CTRL_RGB_POWER_ALT, 0),
                ],
                gap=0.1,
            )
        except BleakError as err:
            raise HomeAssistantError(f"Failed to turn RGB off: {err}") from err

        self._attr_is_on = False
        self.async_write_ha_state()
