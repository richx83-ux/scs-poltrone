"""Shared/global shortcut definitions used by every chair entry."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import (
    CONF_SHORTCUTS,
    DOMAIN,
    SHORTCUT_ACTIONS,
    SHORTCUT_DURATION_DEFAULT,
    SHORTCUT_DURATION_MAX,
    SHORTCUT_DURATION_MIN,
    SHORTCUTS_MAX,
)
from .device import ChairShortcut

STORAGE_KEY = f"{DOMAIN}.shortcuts"
STORAGE_VERSION = 1
DATA_SHORTCUTS = "shortcuts"


def parse_shortcuts(raw: Any) -> list[ChairShortcut]:
    """Validate shortcut definitions from storage or legacy entry data."""
    if not isinstance(raw, list):
        return []

    shortcuts: list[ChairShortcut] = []
    for idx, item in enumerate(raw[:SHORTCUTS_MAX], start=1):
        if not isinstance(item, dict):
            continue
        name = str(item.get("name", "")).strip()
        action = str(item.get("action", "")).strip()
        if not name or action not in SHORTCUT_ACTIONS:
            continue
        try:
            duration = int(item.get("duration", SHORTCUT_DURATION_DEFAULT))
        except (TypeError, ValueError):
            duration = SHORTCUT_DURATION_DEFAULT
        duration = max(SHORTCUT_DURATION_MIN, min(SHORTCUT_DURATION_MAX, duration))
        shortcuts.append(
            ChairShortcut(slot=idx, name=name, action=action, duration=duration)
        )
    return shortcuts


def shortcuts_to_storage(shortcuts: list[ChairShortcut] | list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Serialize shortcuts for storage / UI defaults."""
    result: list[dict[str, Any]] = []
    for item in shortcuts:
        if isinstance(item, ChairShortcut):
            result.append(
                {"name": item.name, "action": item.action, "duration": item.duration}
            )
        else:
            name = str(item.get("name", "")).strip()
            action = str(item.get("action", "")).strip()
            if not name or action not in SHORTCUT_ACTIONS:
                continue
            try:
                duration = int(item.get("duration", SHORTCUT_DURATION_DEFAULT))
            except (TypeError, ValueError):
                duration = SHORTCUT_DURATION_DEFAULT
            duration = max(SHORTCUT_DURATION_MIN, min(SHORTCUT_DURATION_MAX, duration))
            result.append({"name": name, "action": action, "duration": duration})
    return result[:SHORTCUTS_MAX]


def _legacy_entry_shortcuts(entry: ConfigEntry) -> list[ChairShortcut]:
    """Read per-entry shortcuts left from older releases."""
    raw = entry.options.get(CONF_SHORTCUTS)
    if raw in (None, ""):
        raw = entry.data.get(CONF_SHORTCUTS, [])
    return parse_shortcuts(raw)


class ShortcutsStore:
    """Domain-level shortcut list shared by every chair."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._shortcuts: list[ChairShortcut] = []
        self._loaded = False

    @property
    def shortcuts(self) -> list[ChairShortcut]:
        """Current shared shortcuts."""
        return list(self._shortcuts)

    async def async_load(self) -> list[ChairShortcut]:
        """Load from storage, migrating from legacy per-entry options if needed."""
        if self._loaded:
            return self.shortcuts

        data = await self._store.async_load()
        raw = data.get(CONF_SHORTCUTS) if isinstance(data, dict) else None
        shortcuts = parse_shortcuts(raw)

        if not shortcuts:
            for entry in self.hass.config_entries.async_entries(DOMAIN):
                legacy = _legacy_entry_shortcuts(entry)
                if legacy:
                    shortcuts = legacy
                    break
            if shortcuts:
                await self._store.async_save({CONF_SHORTCUTS: shortcuts_to_storage(shortcuts)})

        self._shortcuts = shortcuts
        self._loaded = True
        return self.shortcuts

    async def async_save(self, shortcuts: list[dict[str, Any]] | list[ChairShortcut]) -> list[ChairShortcut]:
        """Persist shared shortcuts and update the in-memory cache."""
        stored = shortcuts_to_storage(shortcuts)
        await self._store.async_save({CONF_SHORTCUTS: stored})
        self._shortcuts = parse_shortcuts(stored)
        self._loaded = True
        return self.shortcuts


async def async_get_shortcuts_store(hass: HomeAssistant) -> ShortcutsStore:
    """Return the domain shortcuts store, creating/loading it once."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    store: ShortcutsStore | None = domain_data.get(DATA_SHORTCUTS)
    if store is None:
        store = ShortcutsStore(hass)
        domain_data[DATA_SHORTCUTS] = store
        await store.async_load()
    elif not store._loaded:  # noqa: SLF001
        await store.async_load()
    return store
