"""RGB light entity — primary type=1 on/off; colour also uses accessory type=9."""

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
    CMD_TYPE_CONTROL,
    CMD_TYPE_SECONDARY,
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
    """Chair RGB / LED.

    Sofa ``led_status`` on/off uses type=1 ``1281``/``1280`` on the primary.

    Poltrone routes second-radio commands with packet **type 9** (``utils.c.d``).
    Colour is therefore sent as type=1 on primary and type=9 on the linked
    accessory (when configured), using NewRGB + RGB1 colour codes.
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

    async def _send(
        self,
        client: SCSPoltroneClient,
        commands: list[tuple[int, int]],
        *,
        cmd_type: int,
        gap: float = 0.15,
    ) -> bool:
        try:
            await client.async_send_ctrls(commands, gap=gap, cmd_type=cmd_type)
            _LOGGER.info(
                "RGB write ok on %s type=%s (%s cmds)",
                client.address,
                cmd_type,
                len(commands),
            )
            return True
        except BleakError as err:
            _LOGGER.warning(
                "RGB failed on %s type=%s: %s", client.address, cmd_type, err
            )
            return False

    def _params(self) -> tuple[int, int]:
        rgb = self._attr_rgb_color or (0, 0, 204)
        brightness = (
            self._attr_brightness if self._attr_brightness not in (None, 0) else 200
        )
        return pack_rgb_param(rgb, brightness), pack_rgb_param_alt(rgb, brightness)

    def _colour_commands(self) -> list[tuple[int, int]]:
        param, param_alt = self._params()
        return [
            (CTRL_RGB_FOLLOWUP, CTRL_RGB_SET),  # 4133:4162 enable
            (CTRL_RGB_SET, param),
            (CTRL_RGB_APPLY, param),
            (CTRL_RGB_FOLLOWUP, CTRL_RGB_APPLY),
            (CTRL_RGB_SIMPLE_ON, param),  # RGB1 / AudioRGB colour
            (CTRL_RGB1_APPLY, param),
            (CTRL_RGB_SET, param_alt),
            (CTRL_RGB_APPLY, param_alt),
            (CTRL_RGB_SIMPLE_ON, param_alt),
            (CTRL_RGB1_APPLY, param_alt),
        ]

    async def async_turn_on(self, **kwargs) -> None:
        """Turn LED on; when colour/brightness given, push colour on both channels."""
        if ATTR_RGB_COLOR in kwargs:
            self._attr_rgb_color = tuple(kwargs[ATTR_RGB_COLOR])  # type: ignore[assignment]
        if ATTR_BRIGHTNESS in kwargs:
            self._attr_brightness = kwargs[ATTR_BRIGHTNESS]

        ok = False
        errors: list[str] = []

        # Power on (works today): simple type=1 1281 on every radio.
        if not await self._send(
            self._device.primary,
            [(CTRL_RGB_SIMPLE_ON, 0)],
            cmd_type=CMD_TYPE_CONTROL,
        ):
            errors.append(f"{self._device.primary.address}: on failed")
        else:
            ok = True

        if self._device.accessory is not None:
            if await self._send(
                self._device.accessory,
                [(CTRL_RGB_SIMPLE_ON, 0)],
                cmd_type=CMD_TYPE_CONTROL,
            ):
                ok = True
            # Accessory channel B uses type 9 in the vendor app.
            if await self._send(
                self._device.accessory,
                [(CTRL_RGB_SIMPLE_ON, 0)],
                cmd_type=CMD_TYPE_SECONDARY,
            ):
                ok = True

        # Colour: primary type 1; linked accessory also type 9 (app channel B).
        colour = self._colour_commands()
        if await self._send(
            self._device.primary, colour, cmd_type=CMD_TYPE_CONTROL, gap=0.12
        ):
            ok = True
        else:
            errors.append(f"{self._device.primary.address}: colour t1 failed")

        if self._device.accessory is not None:
            if await self._send(
                self._device.accessory, colour, cmd_type=CMD_TYPE_CONTROL, gap=0.12
            ):
                ok = True
            if await self._send(
                self._device.accessory, colour, cmd_type=CMD_TYPE_SECONDARY, gap=0.12
            ):
                ok = True

        if not ok:
            raise HomeAssistantError(
                "RGB command failed on all radios: " + "; ".join(errors)
            )

        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        """Turn off with sofa led_status 1280 (no re-apply follow-up)."""
        ok = False
        for client in (self._device.primary, self._device.accessory):
            if client is None:
                continue
            if await self._send(
                client,
                [(CTRL_RGB_SIMPLE_OFF, 0), (CTRL_RGB_APPLY, 0)],
                cmd_type=CMD_TYPE_CONTROL,
                gap=0.2,
            ):
                ok = True
            if client is self._device.accessory and await self._send(
                client,
                [(CTRL_RGB_SIMPLE_OFF, 0), (CTRL_RGB_APPLY, 0)],
                cmd_type=CMD_TYPE_SECONDARY,
                gap=0.2,
            ):
                ok = True
        if not ok:
            raise HomeAssistantError("RGB off failed on all radios")
        self._attr_is_on = False
        self.async_write_ha_state()
