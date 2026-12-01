"""RGB light entity — NewRGB + simple LED on/off + RGB1 colour paths."""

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

# RGB1Activity
CTRL_RGB1_APPLY = 1295  # f8997y2
CTRL_RGB1_MODE_A = 1297  # f8955r2
CTRL_RGB1_MODE_B = 1300  # f8961s2


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SCSPoltroneConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up RGB light on the chair device."""
    async_add_entities([SCSPoltroneRGBLight(entry.runtime_data)])


class SCSPoltroneRGBLight(SCSPoltroneEntity, LightEntity):
    """Chair RGB / LED.

    Poltrone exposes several LED paths; Sofa "led_status" uses simple 1281/1280,
    NewRGBActivity uses 4162/4163, RGB1Activity packs colour into 1281/1295.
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

    async def _send(self, commands: list[tuple[int, int]], gap: float = 0.15) -> None:
        errors: list[str] = []
        ok = 0
        for client in self._targets():
            try:
                await client.async_send_ctrls(commands, gap=gap)
                ok += 1
                _LOGGER.info("RGB write ok on %s (%s cmds)", client.address, len(commands))
            except BleakError as err:
                _LOGGER.warning("RGB failed on %s: %s", client.address, err)
                errors.append(f"{client.address}: {err}")
        if ok == 0:
            raise HomeAssistantError(
                "RGB command failed on all radios: " + "; ".join(errors)
            )

    def _param(self) -> int:
        rgb = self._attr_rgb_color or (0, 0, 204)
        brightness = self._attr_brightness if self._attr_brightness is not None else 200
        if brightness <= 0:
            brightness = 200
        return pack_rgb_param(rgb, brightness)

    async def async_turn_on(self, **kwargs) -> None:
        """Turn on and/or set colour.

        Colour changes (colour picker) match NewRGBActivity: set (4162) then
        apply (4163), plus RGB1 1281/1295 with the packed colour.
        Cold power-on also asserts simple LED on (1281).
        """
        color_change = ATTR_RGB_COLOR in kwargs or ATTR_BRIGHTNESS in kwargs
        if ATTR_RGB_COLOR in kwargs:
            self._attr_rgb_color = tuple(kwargs[ATTR_RGB_COLOR])  # type: ignore[assignment]
        if ATTR_BRIGHTNESS in kwargs:
            self._attr_brightness = kwargs[ATTR_BRIGHTNESS]

        param = self._param()

        if color_change and self._attr_is_on:
            # App colour taps only send set; we also re-apply so LEDs refresh.
            commands = [
                (CTRL_RGB_SET, param),  # NewRGB colour
                (CTRL_RGB_APPLY, param),
                (CTRL_RGB_FOLLOWUP, CTRL_RGB_APPLY),
                (CTRL_RGB_SIMPLE_ON, param),  # RGB1 colour-on
                (CTRL_RGB1_APPLY, param),
            ]
        else:
            # Full power-on path (worked for the user on 0.4.6)
            commands = [
                (CTRL_RGB_SIMPLE_ON, 0),
                (CTRL_RGB_FOLLOWUP, CTRL_RGB_SET),
                (CTRL_RGB_SET, param),
                (CTRL_RGB_APPLY, param),
                (CTRL_RGB_FOLLOWUP, CTRL_RGB_APPLY),
                (CTRL_RGB_SIMPLE_ON, param),
                (CTRL_RGB1_APPLY, param),
            ]

        await self._send(commands)
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        """Turn off — simple 1280 is what sofa led_status uses; also NewRGB/RGB1."""
        await self._send(
            [
                (CTRL_RGB_SIMPLE_OFF, 0),  # 1280 sofa LED off
                (CTRL_RGB_APPLY, 0),  # 4163 NewRGB off
                (CTRL_RGB_FOLLOWUP, CTRL_RGB_APPLY),
                (CTRL_RGB_POWER, 0),
                (CTRL_RGB_POWER_ALT, 0),
                (CTRL_RGB1_APPLY, 0),
                (CTRL_RGB1_MODE_A, 0),
            ],
            gap=0.2,
        )
        self._attr_is_on = False
        self.async_write_ha_state()
