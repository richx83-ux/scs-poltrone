"""SCS Poltrone Home Assistant integration."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, CONF_NAME, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.device_registry import format_mac

from .ble import SCSPoltroneClient
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.COVER, Platform.SELECT]

type SCSPoltroneConfigEntry = ConfigEntry[SCSPoltroneClient]


async def async_setup_entry(hass: HomeAssistant, entry: SCSPoltroneConfigEntry) -> bool:
    """Set up SCS Poltrone from a config entry."""
    address = format_mac(entry.data[CONF_ADDRESS])
    name = entry.data.get(CONF_NAME) or address
    client = SCSPoltroneClient(hass, address, name)

    # Don't fail setup if the sofa is briefly offline — entities will error on use.
    # But do require Bluetooth to be available in HA.
    from homeassistant.components import bluetooth

    if not bluetooth.async_scanner_count(hass, connectable=True):
        raise ConfigEntryNotReady(
            "No connectable Bluetooth scanner/adapter available. "
            "Add a local adapter or an ESPHome Bluetooth Proxy with active connections."
        )

    entry.runtime_data = client
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SCSPoltroneConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
