"""RGB light entity — careful on/off/colour sequences for Poltrone LEDs."""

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
    CTRL_RGB_SIMPLE_OFF,
    CTRL_RGB_SIMPLE_ON,
)
from .device import SCSPoltroneDevice
from .entity import SCSPoltroneEntity
from .protocol import pack_rgb_param, pack_rgb_param_alt

_LOGGER = logging.getLogger(__name__)

CTRL_RGB1_APPLY = 1295


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SCSPoltroneConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up RGB light on the chair device."""
    async_add_entities([SCSPoltroneRGBLight(entry.runtime_data)])


class SCSPoltroneRGBLight(SCSPoltroneEntity, LightEntity):
    """Chair RGB / LED."""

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
                _LOGGER.info("RGB write ok on %s", client.address)
            except BleakError as err:
                _LOGGER.warning("RGB failed on %s: %s", client.address, err)
                errors.append(f"{client.address}: {err}")
        if ok == 0:
            raise HomeAssistantError(
                "RGB command failed on all radios: " + "; ".join(errors)
            )

    def _params(self) -> tuple[int, int]:
        rgb = self._attr_rgb_color or (0, 0, 204)
        # Prefer a strong brightness for colour changes; 0 would look like "off".
        brightness = self._attr_brightness if self._attr_brightness not in (None, 0) else 200
        return pack_rgb_param(rgb, brightness), pack_rgb_param_alt(rgb, brightness)

    def _colour_commands(self, param: int, param_alt: int) -> list[tuple[int, int]]:
        """Colour set for both observed wire packs (app + alt)."""
        return [
            # NewRGBActivity colour tap + apply
            (CTRL_RGB_SET, param),
            (CTRL_RGB_APPLY, param),
            # RGB1Activity colour-in-param
            (CTRL_RGB_SIMPLE_ON, param),
            (CTRL_RGB1_APPLY, param),
            # Alternate byte order some firmwares accept
            (CTRL_RGB_SET, param_alt),
            (CTRL_RGB_APPLY, param_alt),
            (CTRL_RGB_SIMPLE_ON, param_alt),
            (CTRL_RGB1_APPLY, param_alt),
        ]

    async def async_turn_on(self, **kwargs) -> None:
        """Turn on and/or set colour.

        Do **not** send bare ``1281:0`` before colour — that latches the default
        LED and appears to ignore later colour writes on this hardware.
        """
        if ATTR_RGB_COLOR in kwargs:
            self._attr_rgb_color = tuple(kwargs[ATTR_RGB_COLOR])  # type: ignore[assignment]
        if ATTR_BRIGHTNESS in kwargs:
            self._attr_brightness = kwargs[ATTR_BRIGHTNESS]

        param, param_alt = self._params()
        commands: list[tuple[int, int]] = [
            (CTRL_RGB_FOLLOWUP, CTRL_RGB_SET),  # enable colour channel
            *self._colour_commands(param, param_alt),
            (CTRL_RGB_FOLLOWUP, CTRL_RGB_APPLY),
        ]
        await self._send(commands)
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        """Turn off with sofa led_status off only.

        Do **not** send ``4133:4163`` afterward — that follow-up re-applies the
        last colour and turns the LED back on (seen on 0.4.7).
        """
        await self._send(
            [
                (CTRL_RGB_SIMPLE_OFF, 0),  # 1280
                (CTRL_RGB_APPLY, 0),  # 4163:0 without follow-up
            ],
            gap=0.2,
        )
        self._attr_is_on = False
        self.async_write_ha_state()
