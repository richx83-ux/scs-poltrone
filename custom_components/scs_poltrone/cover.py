"""Cover entities for SCS Poltrone motors."""

from __future__ import annotations

from dataclasses import dataclass
import logging

from bleak.exc import BleakError

from homeassistant.components.cover import (
    CoverEntity,
    CoverEntityFeature,
)
from homeassistant.const import CONF_ADDRESS, CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo, format_mac
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import SCSPoltroneConfigEntry
from .ble import SCSPoltroneClient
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
    DEFAULT_MOTION_SECONDS,
    DOMAIN,
)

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
    """Set up cover entities."""
    client = entry.runtime_data
    address = format_mac(entry.data[CONF_ADDRESS])
    name = entry.data.get(CONF_NAME) or address
    async_add_entities(
        SCSPoltroneCover(client, address, name, motor) for motor in MOTORS
    )


class SCSPoltroneCover(CoverEntity):
    """Motor cover that pulses open/close then stops."""

    _attr_supported_features = (
        CoverEntityFeature.OPEN | CoverEntityFeature.CLOSE | CoverEntityFeature.STOP
    )
    _attr_is_closed = None  # Position unknown for hold-to-move furniture
    _attr_has_entity_name = True

    def __init__(
        self,
        client: SCSPoltroneClient,
        address: str,
        device_name: str,
        motor: MotorDesc,
    ) -> None:
        self._client = client
        self._motor = motor
        self._address = address
        self._attr_name = motor.name
        self._attr_unique_id = f"{address}_{motor.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, address)},
            name=device_name,
            manufacturer="SCS Poltrone",
            model="ECBLE sofa",
            connections={("mac", address)},
        )

    async def async_open_cover(self, **kwargs) -> None:
        """Open / raise this motor for the default pulse duration."""
        await self._pulse(self._motor.open_ctrl)

    async def async_close_cover(self, **kwargs) -> None:
        """Close / lower this motor for the default pulse duration."""
        await self._pulse(self._motor.close_ctrl)

    async def async_stop_cover(self, **kwargs) -> None:
        """Send stop."""
        try:
            await self._client.async_send_ctrl(CTRL_STOP)
        except BleakError as err:
            raise HomeAssistantError(f"Failed to stop {self.name}: {err}") from err

    async def _pulse(self, ctrl: int) -> None:
        try:
            await self._client.async_pulse(ctrl, DEFAULT_MOTION_SECONDS, CTRL_STOP)
        except BleakError as err:
            raise HomeAssistantError(f"Failed to move {self.name}: {err}") from err
