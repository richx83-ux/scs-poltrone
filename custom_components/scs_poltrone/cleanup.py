"""Upgrade cleanup for removed telemetry entities."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN
from .device import entry_address

_LOGGER = logging.getLogger(__name__)

# Axes used by the removed 0.7.2/0.7.3 motion sensors.
_TELEMETRY_AXES: tuple[str, ...] = ("all", "footrest", "headrest", "lumbar")


def legacy_telemetry_unique_ids(address: str) -> set[str]:
    """Unique IDs created by the removed telemetry sensor platform."""
    ids = {f"{address}_telemetry_capability"}
    for axis in _TELEMETRY_AXES:
        ids.add(f"{address}_{axis}_motion")
    return ids


def is_legacy_telemetry_unique_id(unique_id: str) -> bool:
    """True when unique_id matches a removed telemetry sensor."""
    if unique_id.endswith("_telemetry_capability"):
        return True
    return any(unique_id.endswith(f"_{axis}_motion") for axis in _TELEMETRY_AXES)


def _purge_deleted_unique_ids(registry: er.EntityRegistry, unique_ids: set[str]) -> int:
    """Drop matching rows from deleted_entities so unique_ids cannot linger."""
    deleted = getattr(registry, "deleted_entities", None)
    if not isinstance(deleted, dict) or not deleted:
        return 0

    removed = 0
    for key in list(deleted):
        # Keys are (entity_domain, platform, unique_id)
        if not isinstance(key, tuple) or len(key) < 3:
            continue
        entity_domain, platform, unique_id = key[0], key[1], key[2]
        if platform != DOMAIN or entity_domain != "sensor":
            continue
        if unique_id in unique_ids or is_legacy_telemetry_unique_id(str(unique_id)):
            deleted.pop(key, None)
            removed += 1
    if removed:
        schedule_save = getattr(registry, "async_schedule_save", None)
        if callable(schedule_save):
            schedule_save()
    return removed


def async_cleanup_legacy_telemetry_entities(
    hass: HomeAssistant, entry: ConfigEntry
) -> int:
    """Remove orphaned telemetry sensor registry entries for this chair.

    Returns the number of active registry entities removed.
    """
    address = entry_address(entry)
    target_ids = legacy_telemetry_unique_ids(address)
    registry = er.async_get(hass)
    removed_entities = 0

    for entity_entry in er.async_entries_for_config_entry(registry, entry.entry_id):
        if entity_entry.domain != "sensor":
            continue
        if entity_entry.unique_id not in target_ids and not is_legacy_telemetry_unique_id(
            entity_entry.unique_id
        ):
            continue
        _LOGGER.info(
            "Removing legacy telemetry entity %s (unique_id=%s)",
            entity_entry.entity_id,
            entity_entry.unique_id,
        )
        registry.async_remove(entity_entry.entity_id)
        removed_entities += 1

    # Also catch entries that lost their config_entry_id but still match by unique_id.
    for unique_id in target_ids:
        entity_id = registry.async_get_entity_id("sensor", DOMAIN, unique_id)
        if entity_id:
            _LOGGER.info(
                "Removing legacy telemetry entity %s (unique_id=%s)",
                entity_id,
                unique_id,
            )
            registry.async_remove(entity_id)
            removed_entities += 1

    purged = _purge_deleted_unique_ids(registry, target_ids)
    if removed_entities or purged:
        _LOGGER.info(
            "Telemetry cleanup for %s: removed %s entities, purged %s deleted unique_ids",
            address,
            removed_entities,
            purged,
        )
    return removed_entities
