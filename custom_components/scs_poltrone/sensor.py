"""Telemetry sensors for SCS Poltrone motion state."""

from __future__ import annotations

from collections.abc import Callable

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import SCSPoltroneConfigEntry
from .cover import MOTORS, MotorDesc
from .device import SCSPoltroneDevice
from .entity import SCSPoltroneEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SCSPoltroneConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up telemetry sensors for each motor axis."""
    device = entry.runtime_data
    entities: list[SensorEntity] = [
        SCSPoltroneMotionSensor(device, motor) for motor in MOTORS
    ]
    entities.append(SCSPoltroneTelemetryCapabilitySensor(device))
    async_add_entities(entities)


class _TelemetryBase(SCSPoltroneEntity, SensorEntity):
    def __init__(self, device: SCSPoltroneDevice) -> None:
        super().__init__(device, device.primary)
        self._unsubscribe: Callable[[], None] | None = None

    async def async_added_to_hass(self) -> None:
        self._unsubscribe = self._device.register_listener(self._handle_telemetry_update)

    async def async_will_remove_from_hass(self) -> None:
        if self._unsubscribe is not None:
            self._unsubscribe()
            self._unsubscribe = None

    @callback
    def _handle_telemetry_update(self) -> None:
        self.async_write_ha_state()


class SCSPoltroneMotionSensor(_TelemetryBase):
    """Sensor exposing opening/closing/stopped state for one axis."""

    def __init__(self, device: SCSPoltroneDevice, motor: MotorDesc) -> None:
        super().__init__(device)
        self._motor = motor
        self._attr_name = f"{motor.name} motion"
        self._attr_unique_id = f"{device.address}_{motor.key}_motion"
        self._attr_icon = "mdi:swap-vertical"

    @property
    def native_value(self) -> str:
        return self._device.telemetry.axes[self._motor.key].state.value

    @property
    def extra_state_attributes(self) -> dict[str, str | int | bool | None]:
        return self._device.telemetry.axis_attributes(self._motor.key)


class SCSPoltroneTelemetryCapabilitySensor(_TelemetryBase):
    """Sensor indicating available telemetry capability."""

    _attr_name = "Telemetry capability"
    _attr_icon = "mdi:information-outline"

    def __init__(self, device: SCSPoltroneDevice) -> None:
        super().__init__(device)
        self._attr_unique_id = f"{device.address}_telemetry_capability"

    @property
    def native_value(self) -> str:
        if self._device.telemetry.absolute_position_supported:
            return "absolute_position"
        if self._device.telemetry.notify_frames_seen > 0:
            return "movement_state_with_notify"
        return "movement_state_command_fallback"

    @property
    def extra_state_attributes(self) -> dict[str, str | int | bool | None]:
        return {
            "notify_frames_seen": self._device.telemetry.notify_frames_seen,
            "last_notify_hex": self._device.telemetry.last_notify_hex,
            "absolute_position_supported": self._device.telemetry.absolute_position_supported,
            "notes": "No absolute position bytes observed in current protocol mapping.",
        }
