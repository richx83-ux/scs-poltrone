"""SCS Poltrone Home Assistant integration."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .ble import SCSPoltroneClient
from .device import (
    SCSPoltroneDevice,
    entry_address,
    entry_linked_address,
    entry_motion_seconds,
    entry_name,
)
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
    """Set up the SCS Poltrone domain (shared shortcut store)."""
    await async_get_shortcuts_store(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: SCSPoltroneConfigEntry) -> bool:
    """Set up SCS Poltrone from a config entry (one entry = one chair)."""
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
    """Migrate old config entries (no-op schema bump after telemetry abort)."""
    if entry.version < 2:
        _LOGGER.info(
            "Migrating config entry %s from version %s to version 2",
            entry.entry_id,
            entry.version,
        )
        hass.config_entries.async_update_entry(entry, version=2)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SCSPoltroneConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_reload_entry(hass: HomeAssistant, entry: SCSPoltroneConfigEntry) -> None:
    """Reload when options/data change (name, linked MAC, motion, or shortcuts)."""
    await hass.config_entries.async_reload(entry.entry_id)
