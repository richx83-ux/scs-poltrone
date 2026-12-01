"""RGB light entity — one GATT session per radio for on+colour."""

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

    On/off use sofa ``led_status`` (1281/1280). Colour uses NewRGB + RGB1 codes.

    Important: on + colour are sent in **one** GATT session per radio. Earlier
    builds reconnected between on and colour, so on worked and colour did not.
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

    def _on_with_colour_commands(self) -> list[tuple[int, int]]:
        """Single-session: power on then colour (both wire packs)."""
        param, param_alt = self._params()
        return [
            (CTRL_RGB_SIMPLE_ON, 0),
            (CTRL_RGB_FOLLOWUP, CTRL_RGB_SET),
            (CTRL_RGB_SET, param),
            (CTRL_RGB_APPLY, param),
            (CTRL_RGB_FOLLOWUP, CTRL_RGB_APPLY),
            (CTRL_RGB_SIMPLE_ON, param),
            (CTRL_RGB1_APPLY, param),
            (CTRL_RGB_SET, param_alt),
            (CTRL_RGB_APPLY, param_alt),
            (CTRL_RGB_SIMPLE_ON, param_alt),
            (CTRL_RGB1_APPLY, param_alt),
        ]

    def _colour_only_commands(self) -> list[tuple[int, int]]:
        """Colour change while already on — no bare 1281:0."""
        param, param_alt = self._params()
        return [
            (CTRL_RGB_FOLLOWUP, CTRL_RGB_SET),
            (CTRL_RGB_SET, param),
            (CTRL_RGB_APPLY, param),
            (CTRL_RGB_FOLLOWUP, CTRL_RGB_APPLY),
            (CTRL_RGB_SIMPLE_ON, param),
            (CTRL_RGB1_APPLY, param),
            (CTRL_RGB_SET, param_alt),
            (CTRL_RGB_APPLY, param_alt),
            (CTRL_RGB_SIMPLE_ON, param_alt),
            (CTRL_RGB1_APPLY, param_alt),
        ]

    async def _broadcast(
        self, commands: list[tuple[int, int]], *, gap: float = 0.12
    ) -> None:
        ok = False
        errors: list[str] = []

        if await self._send(
            self._device.primary, commands, cmd_type=CMD_TYPE_CONTROL, gap=gap
        ):
            ok = True
        else:
            errors.append(f"{self._device.primary.address} t1")

        if self._device.accessory is not None:
            if await self._send(
                self._device.accessory, commands, cmd_type=CMD_TYPE_CONTROL, gap=gap
            ):
                ok = True
            else:
                errors.append(f"{self._device.accessory.address} t1")
            if await self._send(
                self._device.accessory, commands, cmd_type=CMD_TYPE_SECONDARY, gap=gap
            ):
                ok = True
            else:
                errors.append(f"{self._device.accessory.address} t9")

        if not ok:
            raise HomeAssistantError(
                "RGB command failed on all radios: " + "; ".join(errors)
            )

    async def async_turn_on(self, **kwargs) -> None:
        """Turn on and/or set colour in one session per radio."""
        if ATTR_RGB_COLOR in kwargs:
            self._attr_rgb_color = tuple(kwargs[ATTR_RGB_COLOR])  # type: ignore[assignment]
        if ATTR_BRIGHTNESS in kwargs:
            self._attr_brightness = kwargs[ATTR_BRIGHTNESS]

        color_kwargs = ATTR_RGB_COLOR in kwargs or ATTR_BRIGHTNESS in kwargs
        if color_kwargs and self._attr_is_on:
            commands = self._colour_only_commands()
        else:
            commands = self._on_with_colour_commands()

        await self._broadcast(commands)
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        """Turn off — 1280 (+ 4163:0), no re-apply follow-up."""
        await self._broadcast(
            [(CTRL_RGB_SIMPLE_OFF, 0), (CTRL_RGB_APPLY, 0)],
            gap=0.2,
        )
        self._attr_is_on = False
        self.async_write_ha_state()
