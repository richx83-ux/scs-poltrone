"""SCS Poltrone Home Assistant integration."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .ble import SCSPoltroneClient
from .cleanup import (
    async_cleanup_legacy_telemetry_entities,
    async_cleanup_rgb_without_linked_mac,
)
from .device import (
    SCSPoltroneDevice,
    entry_address,
    entry_linked_address,
    entry_motion_seconds,
    entry_name,
)
from .frontend import async_register_frontend
from .shortcuts import async_get_shortcuts_store

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.COVER,
    Platform.SELECT,
    Platform.BUTTON,
    Platform.LIGHT,
]

type SCSPoltroneConfigEntry = ConfigEntry[SCSPoltroneDevice]


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up the SCS Poltrone domain (shared shortcut store + chair card)."""
    await async_get_shortcuts_store(hass)
    # Register static path + Lovelace module even before any entry loads.
    await async_register_frontend(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: SCSPoltroneConfigEntry) -> bool:
    """Set up SCS Poltrone from a config entry (one entry = one chair)."""
    # Re-ensure frontend on every entry setup/reload (HACS update without full
    # domain restart still restores the module resource if it was removed).
    await async_register_frontend(hass)

    # Drop Unavailable leftovers from the aborted 0.7.2/0.7.3 telemetry sensors.
    async_cleanup_legacy_telemetry_entities(hass, entry)
    # Drop RGB light when Linked accessory MAC is empty (incl. after Configure clear).
    async_cleanup_rgb_without_linked_mac(hass, entry)

    address = entry_address(entry)
    linked = entry_linked_address(entry)
    name = entry_name(entry)
    motion_seconds = entry_motion_seconds(entry)
    store = await async_get_shortcuts_store(hass)
    shortcuts = store.shortcuts

    primary = SCSPoltroneClient(hass, address, name)
    accessory = (
        SCSPoltroneClient(hass, linked, f"{name} accessory") if linked else None
    )

    from homeassistant.components import bluetooth

    if not bluetooth.async_scanner_count(hass, connectable=True):
        raise ConfigEntryNotReady(
            "No connectable Bluetooth scanner/adapter available. "
            "Add a local adapter or an ESPHome Bluetooth Proxy with active connections."
        )

    entry.runtime_data = SCSPoltroneDevice(
        primary=primary,
        accessory=accessory,
        address=address,
        linked_address=linked,
        name=name,
        motion_seconds=motion_seconds,
        shortcuts=shortcuts,
    )
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Migrate old config entries and purge leftover entity registry rows."""
    if entry.version < 3:
        _LOGGER.info(
            "Migrating config entry %s from version %s to version 3 "
            "(telemetry entity registry cleanup)",
            entry.entry_id,
            entry.version,
        )
        async_cleanup_legacy_telemetry_entities(hass, entry)
        hass.config_entries.async_update_entry(entry, version=3)

    if entry.version < 4:
        _LOGGER.info(
            "Migrating config entry %s from version %s to version 4 "
            "(RGB entity registry cleanup when no linked MAC)",
            entry.entry_id,
            entry.version,
        )
        async_cleanup_rgb_without_linked_mac(hass, entry)
        hass.config_entries.async_update_entry(entry, version=4)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SCSPoltroneConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_reload_entry(hass: HomeAssistant, entry: SCSPoltroneConfigEntry) -> None:
    """Reload when options/data change (name, linked MAC, motion, or shortcuts)."""
    await hass.config_entries.async_reload(entry.entry_id)
