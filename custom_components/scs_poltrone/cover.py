"""Cover entities for SCS Poltrone motors."""

from __future__ import annotations

from dataclasses import dataclass
import logging
from collections.abc import Callable

from bleak.exc import BleakError

from homeassistant.components.cover import (
    CoverEntity,
    CoverEntityFeature,
)
from homeassistant.core import HomeAssistant, callback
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
from .telemetry import MotionState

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
        self._unsubscribe: Callable[[], None] | None = None

    async def async_added_to_hass(self) -> None:
        """Subscribe to telemetry updates."""
        self._unsubscribe = self._device.register_listener(self._handle_telemetry_update)

    async def async_will_remove_from_hass(self) -> None:
        """Unsubscribe from telemetry updates."""
        if self._unsubscribe is not None:
            self._unsubscribe()
            self._unsubscribe = None

    @callback
    def _handle_telemetry_update(self) -> None:
        self.async_write_ha_state()

    @property
    def is_opening(self) -> bool | None:
        return self._device.telemetry.axes[self._motor.key].state == MotionState.OPENING

    @property
    def is_closing(self) -> bool | None:
        return self._device.telemetry.axes[self._motor.key].state == MotionState.CLOSING

    @property
    def extra_state_attributes(self) -> dict[str, str | int | bool | None]:
        attrs = self._device.telemetry.axis_attributes(self._motor.key)
        attrs["motion_state"] = self._device.telemetry.axes[self._motor.key].state.value
        attrs["telemetry_confidence"] = (
            "notify"
            if attrs["telemetry_source"] == "notify"
            else "command_fallback"
        )
        return attrs

    async def async_open_cover(self, **kwargs) -> None:
        """Open / raise this motor for the configured pulse duration."""
        self._device.telemetry.set_command_state(
            self._motor.key, MotionState.OPENING, self._motor.open_ctrl
        )
        self._device.notify_listeners()
        await self._pulse(self._motor.open_ctrl)

    async def async_close_cover(self, **kwargs) -> None:
        """Close / lower this motor for the configured pulse duration."""
        self._device.telemetry.set_command_state(
            self._motor.key, MotionState.CLOSING, self._motor.close_ctrl
        )
        self._device.notify_listeners()
        await self._pulse(self._motor.close_ctrl)

    async def async_stop_cover(self, **kwargs) -> None:
        """Send stop."""
        try:
            await self._client.async_send_ctrl(
                CTRL_STOP, notify_callback=self._on_notify_payload
            )
            self._mark_stopped()
        except BleakError as err:
            raise HomeAssistantError(f"Failed to stop {self.name}: {err}") from err

    def _mark_stopped(self) -> None:
        self._device.telemetry.set_command_state(self._motor.key, MotionState.STOPPED, CTRL_STOP)
        self._device.notify_listeners()

    def _on_notify_payload(self, payload: bytes) -> None:
        changed = self._device.telemetry.update_from_notify(payload)
        _LOGGER.debug(
            "%s %s notify=%s changed=%s",
            self._device.name,
            self._motor.key,
            payload.hex(),
            changed,
        )
        self._device.notify_listeners()

    async def _pulse(self, ctrl: int) -> None:
        try:
            await self._client.async_pulse(
                ctrl,
                float(self._device.motion_seconds),
                CTRL_STOP,
                notify_callback=self._on_notify_payload,
            )
            self._mark_stopped()
        except BleakError as err:
            raise HomeAssistantError(f"Failed to move {self.name}: {err}") from err
