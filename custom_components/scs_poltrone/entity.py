"""Shared entity helpers for SCS Poltrone."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, CONF_NAME
from homeassistant.helpers.device_registry import DeviceInfo, format_mac
from homeassistant.helpers.entity import Entity

from .ble import SCSPoltroneClient
from .const import DOMAIN


def async_entry_address(entry: ConfigEntry) -> str:
    """Return the normalized MAC for a config entry."""
    return format_mac(entry.data[CONF_ADDRESS])


def async_device_name(entry: ConfigEntry) -> str:
    """Friendly name: options override, then data, then MAC."""
    address = async_entry_address(entry)
    return (
        entry.options.get(CONF_NAME)
        or entry.data.get(CONF_NAME)
        or entry.title
        or address
    )


class SCSPoltroneEntity(Entity):
    """Base entity tied to one chair (one config entry / MAC)."""

    _attr_has_entity_name = True

    def __init__(
        self,
        client: SCSPoltroneClient,
        address: str,
        device_name: str,
    ) -> None:
        self._client = client
        self._address = address
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, address)},
            name=device_name,
            manufacturer="SCS Poltrone",
            model="ECBLE sofa",
            connections={("mac", address)},
        )
