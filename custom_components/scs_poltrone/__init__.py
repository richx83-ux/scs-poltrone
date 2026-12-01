"""SCS Poltrone Home Assistant integration."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .ble import SCSPoltroneClient
from .const import DOMAIN
from .entity import async_device_name, async_entry_address

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.COVER, Platform.SELECT, Platform.BUTTON]

type SCSPoltroneConfigEntry = ConfigEntry[SCSPoltroneClient]


async def async_setup_entry(hass: HomeAssistant, entry: SCSPoltroneConfigEntry) -> bool:
    """Set up SCS Poltrone from a config entry (one entry = one chair)."""
    address = async_entry_address(entry)
    name = async_device_name(entry)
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
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SCSPoltroneConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_reload_entry(hass: HomeAssistant, entry: SCSPoltroneConfigEntry) -> None:
    """Reload when options/data change (e.g. friendly name)."""
    await hass.config_entries.async_reload(entry.entry_id)
