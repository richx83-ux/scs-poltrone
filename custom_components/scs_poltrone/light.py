"""RGB light entity — send to every radio; include NewRGB + RGB1 command paths."""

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
    CTRL_RGB_SIMPLE_ON,
)
from .device import SCSPoltroneDevice
from .entity import SCSPoltroneEntity
from .protocol import pack_rgb_param

_LOGGER = logging.getLogger(__name__)

# RGB1Activity power/colour codes (model path that packs colour into 1281/1295)
CTRL_RGB1_APPLY = 1295  # f8997y2


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SCSPoltroneConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up RGB light on the chair device."""
    async_add_entities([SCSPoltroneRGBLight(entry.runtime_data)])


class SCSPoltroneRGBLight(SCSPoltroneEntity, LightEntity):
    """Chair RGB / LED.

    Writes are sent to **every** available radio (linked accessory and primary).
    Stopping after the first GATT success was wrong: the accessory can ACK writes
    without driving the LEDs, which skipped the chair radio entirely.

    Command blast covers both Poltrone UI paths:
    - NewRGBActivity: 4133/4162 → 4162 → 4163 → 4133/4163
    - RGB1Activity: 1281(param) → 1295(param)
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
        targets: list[SCSPoltroneClient] = [self._device.primary]
        if self._device.accessory is not None:
            targets.append(self._device.accessory)
        return targets

    async def _send(self, commands: list[tuple[int, int]]) -> None:
        errors: list[str] = []
        ok = 0
        # Always try every radio. First-success-wins skipped the working radio
        # when the other ACK'd but did not drive the LEDs.
        for client in self._targets():
            try:
                await client.async_send_ctrls(commands, gap=0.12)
                ok += 1
                _LOGGER.info("RGB write ok on %s", client.address)
            except BleakError as err:
                _LOGGER.warning("RGB failed on %s: %s", client.address, err)
                errors.append(f"{client.address}: {err}")
        if ok == 0:
            raise HomeAssistantError(
                "RGB command failed on all radios: " + "; ".join(errors)
            )

    async def async_turn_on(self, **kwargs) -> None:
        """Power on / set colour using NewRGB + RGB1 command paths."""
        if ATTR_RGB_COLOR in kwargs:
            self._attr_rgb_color = kwargs[ATTR_RGB_COLOR]
        if ATTR_BRIGHTNESS in kwargs:
            self._attr_brightness = kwargs[ATTR_BRIGHTNESS]

        rgb = self._attr_rgb_color or (0, 0, 204)
        brightness = self._attr_brightness or 200
        param = pack_rgb_param(rgb, brightness)

        await self._send(
            [
                # NewRGBActivity (non-5002)
                (CTRL_RGB_FOLLOWUP, CTRL_RGB_SET),
                (CTRL_RGB_SET, param),
                (CTRL_RGB_APPLY, param),
                (CTRL_RGB_FOLLOWUP, CTRL_RGB_APPLY),
                # RGB1Activity — colour packed into simple/on apply codes
                (CTRL_RGB_SIMPLE_ON, param),
                (CTRL_RGB1_APPLY, param),
            ]
        )

        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        """Power off on both protocol families."""
        await self._send(
            [
                (CTRL_RGB_APPLY, 0),
                (CTRL_RGB_FOLLOWUP, CTRL_RGB_APPLY),
                (CTRL_RGB1_APPLY, 0),
            ]
        )

        self._attr_is_on = False
        self.async_write_ha_state()
