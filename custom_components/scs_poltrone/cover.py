"""Cover entities for SCS Poltrone motors."""

from __future__ import annotations

from dataclasses import dataclass
import logging

from bleak.exc import BleakError

from homeassistant.components.cover import (
    CoverEntity,
    CoverEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import SCSPoltroneConfigEntry
from .const import (
    CTRL_ALL_CLOSE,
    CTRL_ALL_OPEN,
    CTRL_FOOTREST_DOWN,
    CTRL_FOOTREST_UP,
    CTRL_HEADREST_CLOSE,
    CTRL_HEADREST_OPEN,
    CTRL_LUMBAR_CLOSE,
    CTRL_LUMBAR_OPEN,
    CTRL_STOP,
)
from .device import SCSPoltroneDevice
from .entity import SCSPoltroneEntity

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class MotorDesc:
    """Description of a motor channel."""

    key: str
    name: str
    open_ctrl: int
    close_ctrl: int


MOTORS = (
    MotorDesc("all", "All", CTRL_ALL_OPEN, CTRL_ALL_CLOSE),
    MotorDesc("footrest", "Footrest", CTRL_FOOTREST_UP, CTRL_FOOTREST_DOWN),
    MotorDesc("headrest", "Headrest", CTRL_HEADREST_OPEN, CTRL_HEADREST_CLOSE),
    MotorDesc("lumbar", "Lumbar", CTRL_LUMBAR_OPEN, CTRL_LUMBAR_CLOSE),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SCSPoltroneConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up cover entities on the primary chair radio."""
    device = entry.runtime_data
    async_add_entities(SCSPoltroneCover(device, motor) for motor in MOTORS)


class SCSPoltroneCover(SCSPoltroneEntity, CoverEntity):
    """Motor cover that pulses open/close then stops."""

    _attr_supported_features = (
        CoverEntityFeature.OPEN | CoverEntityFeature.CLOSE | CoverEntityFeature.STOP
    )
    _attr_is_closed = None

    def __init__(self, device: SCSPoltroneDevice, motor: MotorDesc) -> None:
        super().__init__(device, device.primary)
        self._motor = motor
        self._attr_name = motor.name
        self._attr_unique_id = f"{device.address}_{motor.key}"

    async def async_open_cover(self, **kwargs) -> None:
        """Open / raise this motor for the configured pulse duration."""
        await self._pulse(self._motor.open_ctrl)

    async def async_close_cover(self, **kwargs) -> None:
        """Close / lower this motor for the configured pulse duration."""
        await self._pulse(self._motor.close_ctrl)

    async def async_stop_cover(self, **kwargs) -> None:
        """Send stop."""
        try:
            await self._client.async_send_ctrl(CTRL_STOP)
        except BleakError as err:
            raise HomeAssistantError(f"Failed to stop {self.name}: {err}") from err

    async def _pulse(self, ctrl: int) -> None:
        try:
            await self._client.async_pulse(
                ctrl, float(self._device.motion_seconds), CTRL_STOP
            )
        except BleakError as err:
            raise HomeAssistantError(f"Failed to move {self.name}: {err}") from err
