"""RGB light — Poltrone model-5002 colour presets on the linked accessory."""

from __future__ import annotations

import logging
import math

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
    CTRL_RGB_SIMPLE_OFF,
    CTRL_RGB_SIMPLE_ON,
)
from .device import SCSPoltroneDevice, entry_linked_address
from .entity import SCSPoltroneEntity

_LOGGER = logging.getLogger(__name__)

# NewRGBActivity model 5002 colour button indices (not raw RGB).
# Live laptop test: accessory DC:32… turned red/green with 1281/1295 + these ids.
_PRESETS: tuple[tuple[str, tuple[int, int, int], int], ...] = (
    ("red", (255, 0, 0), 16776961),
    ("green", (0, 255, 0), 16776962),
    ("blue", (0, 0, 255), 16776963),
    ("yellow", (255, 255, 0), 16776964),
    ("teal", (0, 255, 255), 16776965),
    ("purple", (255, 0, 255), 16776966),
    ("orange", (255, 128, 0), 16776964),  # nearest phone preset (yellow family)
    ("white", (255, 255, 255), 16776967),
)

# RGB1 / 5002 apply code (f8997y2)
CTRL_RGB1_APPLY = 1295
_DEFAULT_BRIGHTNESS = 30


def _nearest_preset(rgb: tuple[int, int, int]) -> tuple[str, int]:
    """Map an HA RGB colour to the closest Poltrone 5002 preset index."""
    r, g, b = rgb
    best_name = _PRESETS[0][0]
    best_idx = _PRESETS[0][2]
    best_dist = float("inf")
    for name, (pr, pg, pb), idx in _PRESETS:
        dist = math.sqrt((r - pr) ** 2 + (g - pg) ** 2 + (b - pb) ** 2)
        if dist < best_dist:
            best_dist = dist
            best_name = name
            best_idx = idx
    return best_name, best_idx


def _pack_preset(index: int, brightness: int) -> int:
    """Pack (preset_index << 8) | brightness as used by NewRGBActivity 5002."""
    bright = max(0, min(255, brightness))
    return ((index & 0xFFFFFF) << 8) | bright


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SCSPoltroneConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up RGB light only when a linked accessory MAC is configured."""
    # Gate on entry options/data as well as runtime_data so an empty Linked
    # accessory MAC never exposes or recreates the light entity.
    if not entry_linked_address(entry):
        return
    device = entry.runtime_data
    if not device.linked_address or device.accessory is None:
        return
    async_add_entities([SCSPoltroneRGBLight(device)])


class SCSPoltroneRGBLight(SCSPoltroneEntity, LightEntity):
    """Chair RGB using model-5002 preset indices on the linked accessory.

    Validated live: linked accessory accepts ``1281``/``1295`` with packed
    preset index and changes red/green. Raw ``4162`` RGB packs did not.
    """

    _attr_name = "RGB"
    _attr_supported_color_modes = {ColorMode.RGB}
    _attr_color_mode = ColorMode.RGB

    def __init__(self, device: SCSPoltroneDevice) -> None:
        assert device.accessory is not None
        super().__init__(device, device.accessory)
        self._attr_unique_id = f"{device.address}_rgb"
        self._attr_is_on = False
        self._attr_brightness = _DEFAULT_BRIGHTNESS
        self._attr_rgb_color = (255, 0, 0)

    def _targets(self) -> list[SCSPoltroneClient]:
        # Linked accessory only — RGB entity exists only when MAC is set.
        assert self._device.accessory is not None
        return [self._device.accessory]

    def _param(self) -> tuple[str, int]:
        rgb = self._attr_rgb_color or (255, 0, 0)
        brightness = self._attr_brightness
        if brightness is None or brightness <= 0:
            brightness = _DEFAULT_BRIGHTNESS
        # HA colour UI often sends 255; app presets use ~30.
        app_brightness = max(1, min(255, round(brightness * _DEFAULT_BRIGHTNESS / 255)))
        name, index = _nearest_preset(tuple(rgb))  # type: ignore[arg-type]
        return name, _pack_preset(index, app_brightness)

    async def _send(self, commands: list[tuple[int, int]]) -> None:
        errors: list[str] = []
        ok = False
        for client in self._targets():
            try:
                await client.async_send_ctrls(
                    commands, gap=0.15, cmd_type=CMD_TYPE_CONTROL
                )
                _LOGGER.info("RGB ok on %s cmds=%s", client.address, commands)
                ok = True
                # First success is enough (accessory usually wins).
                return
            except BleakError as err:
                _LOGGER.warning("RGB fail on %s: %s", client.address, err)
                errors.append(f"{client.address}: {err}")
        if not ok:
            raise HomeAssistantError(
                "RGB command failed on all radios: " + "; ".join(errors)
            )

    async def async_turn_on(self, **kwargs) -> None:
        """Set a 5002 colour preset (and power on via 1295)."""
        if ATTR_RGB_COLOR in kwargs:
            self._attr_rgb_color = tuple(kwargs[ATTR_RGB_COLOR])  # type: ignore[assignment]
        if ATTR_BRIGHTNESS in kwargs:
            self._attr_brightness = kwargs[ATTR_BRIGHTNESS]

        name, param = self._param()
        _LOGGER.debug("RGB preset=%s param=%s", name, param)
        # Colour button path (1281) + power/apply (1295) — both used by app.
        await self._send(
            [
                (CTRL_RGB_SIMPLE_ON, param),
                (CTRL_RGB1_APPLY, param),
            ]
        )
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        """Power off preset LED (1295:0) and simple led_status off."""
        await self._send(
            [
                (CTRL_RGB1_APPLY, 0),
                (CTRL_RGB_SIMPLE_OFF, 0),
            ]
        )
        self._attr_is_on = False
        self.async_write_ha_state()
