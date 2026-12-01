"""Shared entity helpers for SCS Poltrone."""

from __future__ import annotations

from homeassistant.helpers.entity import Entity

from .ble import SCSPoltroneClient
from .device import SCSPoltroneDevice

# Back-compat re-exports used by older platform imports
from .device import entry_address as async_entry_address  # noqa: F401
from .device import entry_name as async_device_name  # noqa: F401


class SCSPoltroneEntity(Entity):
    """Base entity tied to one chair config entry (possibly two radios)."""

    _attr_has_entity_name = True

    def __init__(
        self,
        device: SCSPoltroneDevice,
        client: SCSPoltroneClient,
    ) -> None:
        self._device = device
        self._client = client
        self._address = device.address
        self._attr_device_info = device.device_info
