"""RGB light — NewRGBActivity sequence (enable + 4162 colour)."""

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
)
from .device import SCSPoltroneDevice
from .entity import SCSPoltroneEntity
from .protocol import pack_rgb_param

_LOGGER = logging.getLogger(__name__)

# NewRGB preset buttons use ~0xCC channel values and lightvalue default 30.
_APP_CHANNEL_MAX = 204
_DEFAULT_BRIGHTNESS = 30


def _to_app_rgb(rgb: tuple[int, int, int]) -> tuple[int, int, int]:
    """Scale HA 0-255 channels into the 0xCC range the phone presets use."""
    return tuple(int(max(0, min(255, c)) * _APP_CHANNEL_MAX / 255) for c in rgb)  # type: ignore[return-value]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SCSPoltroneConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up RGB light on the chair device."""
    async_add_entities([SCSPoltroneRGBLight(entry.runtime_data)])


class SCSPoltroneRGBLight(SCSPoltroneEntity, LightEntity):
    """Chair RGB matching Poltrone NewRGBActivity presets.

    Phone colour buttons send ``4162`` with packed colour after RGB mode is
    enabled with ``4133:4162``. Simple ``1281`` led_status on puts the sofa in
    a mode that ignores colour — do not send it here.
    """

    _attr_name = "RGB"
    _attr_supported_color_modes = {ColorMode.RGB}
    _attr_color_mode = ColorMode.RGB

    def __init__(self, device: SCSPoltroneDevice) -> None:
        super().__init__(device, device.primary)
        self._attr_unique_id = f"{device.address}_rgb"
        self._attr_is_on = False
        self._attr_brightness = _DEFAULT_BRIGHTNESS
        self._attr_rgb_color = (255, 0, 0)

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
                "RGB ok %s type=%s cmds=%s", client.address, cmd_type, len(commands)
            )
            return True
        except BleakError as err:
            _LOGGER.warning("RGB fail %s type=%s: %s", client.address, cmd_type, err)
            return False

    def _param(self) -> int:
        rgb = _to_app_rgb(self._attr_rgb_color or (255, 0, 0))
        brightness = self._attr_brightness
        if brightness is None or brightness <= 0:
            brightness = _DEFAULT_BRIGHTNESS
        # HA colour UI often sends brightness=255; app presets use ~30.
        app_brightness = max(1, min(255, round(brightness * _DEFAULT_BRIGHTNESS / 255)))
        return pack_rgb_param(rgb, app_brightness)

    def _colour_commands(self) -> list[tuple[int, int]]:
        """Exact NewRGB path: enable, set, apply, follow-up."""
        param = self._param()
        return [
            (CTRL_RGB_FOLLOWUP, CTRL_RGB_SET),  # 4133:4162
            (CTRL_RGB_SET, param),  # 4162 — preset buttons
            (CTRL_RGB_APPLY, param),  # 4163 — power/apply
            (CTRL_RGB_FOLLOWUP, CTRL_RGB_APPLY),  # 4133:4163
        ]

    async def _broadcast(self, commands: list[tuple[int, int]], gap: float = 0.15) -> None:
        ok = False
        errors: list[str] = []

        if await self._send(
            self._device.primary, commands, cmd_type=CMD_TYPE_CONTROL, gap=gap
        ):
            ok = True
        else:
            errors.append(f"{self._device.primary.address} t1")

        if self._device.accessory is not None:
            for cmd_type in (CMD_TYPE_CONTROL, CMD_TYPE_SECONDARY):
                if await self._send(
                    self._device.accessory, commands, cmd_type=cmd_type, gap=gap
                ):
                    ok = True
                else:
                    errors.append(f"{self._device.accessory.address} t{cmd_type}")

        if not ok:
            raise HomeAssistantError(
                "RGB command failed on all radios: " + "; ".join(errors)
            )

    async def async_turn_on(self, **kwargs) -> None:
        """Enable RGB mode and set colour (never simple-1281)."""
        if ATTR_RGB_COLOR in kwargs:
            self._attr_rgb_color = tuple(kwargs[ATTR_RGB_COLOR])  # type: ignore[assignment]
        if ATTR_BRIGHTNESS in kwargs:
            self._attr_brightness = kwargs[ATTR_BRIGHTNESS]

        await self._broadcast(self._colour_commands())
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        """RGB off via 4163:0; also 1280 if sofa was in simple led_status mode."""
        await self._broadcast(
            [
                (CTRL_RGB_APPLY, 0),
                (CTRL_RGB_SIMPLE_OFF, 0),
            ],
            gap=0.2,
        )
        self._attr_is_on = False
        self.async_write_ha_state()
