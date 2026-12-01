"""RGB light entity — primary chair radio (accessory optional best-effort)."""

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
    """Set up RGB light on the chair device."""
    async_add_entities([SCSPoltroneRGBLight(entry.runtime_data)])


class SCSPoltroneRGBLight(SCSPoltroneEntity, LightEntity):
    """Chair RGB / LED.

    Live GATT tests showed colour writes succeed on the **primary** chair
    radio. A linked accessory is still tried best-effort (some installs may
    put lighting there), but primary failure is what fails the entity.
    """

    _attr_name = "RGB"
    _attr_supported_color_modes = {ColorMode.RGB}
    _attr_color_mode = ColorMode.RGB

    def __init__(self, device: SCSPoltroneDevice) -> None:
        super().__init__(device, device.primary)
        self._attr_unique_id = f"{device.address}_rgb"
        self._attr_is_on = False
        self._attr_brightness = 200
        self._attr_rgb_color = (0, 0, 204)

    def _targets(self) -> list[SCSPoltroneClient]:
        # Primary first (confirmed working). Accessory optional.
        targets = [self._device.primary]
        if self._device.accessory is not None:
            targets.append(self._device.accessory)
        return targets

    async def _send_all(self, commands: list[tuple[int, int]]) -> None:
        primary = self._device.primary
        accessory = self._device.accessory
        primary_error: Exception | None = None

        try:
            await primary.async_send_ctrls(commands, gap=0.15)
        except BleakError as err:
            _LOGGER.warning("RGB command failed on primary %s: %s", primary.address, err)
            primary_error = err

        if accessory is not None:
            try:
                await accessory.async_send_ctrls(commands, gap=0.15)
            except BleakError as err:
                # Accessory may be offline / unrelated radio — do not fail the light.
                _LOGGER.debug(
                    "RGB accessory %s skipped: %s", accessory.address, err
                )

        if primary_error is not None:
            raise HomeAssistantError(
                f"RGB command failed on {primary.address}: {primary_error}"
            ) from primary_error

    async def async_turn_on(self, **kwargs) -> None:
        """Enable LED, set colour, apply (validated against Poltrone + live GATT)."""
        if ATTR_RGB_COLOR in kwargs:
            self._attr_rgb_color = kwargs[ATTR_RGB_COLOR]
        if ATTR_BRIGHTNESS in kwargs:
            self._attr_brightness = kwargs[ATTR_BRIGHTNESS]

        rgb = self._attr_rgb_color or (0, 0, 204)
        brightness = self._attr_brightness or 200
        param = pack_rgb_param(rgb, brightness)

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
