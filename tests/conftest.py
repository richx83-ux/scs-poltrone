"""Minimal homeassistant stubs so pure unit tests import without Core installed."""

from __future__ import annotations

import sys
from types import ModuleType


def _ensure_module(name: str) -> ModuleType:
    if name in sys.modules:
        return sys.modules[name]
    module = ModuleType(name)
    sys.modules[name] = module
    return module


def pytest_configure() -> None:
    """Install lightweight stubs before test collection imports the integration."""
    if "homeassistant" in sys.modules and hasattr(sys.modules["homeassistant"], "config_entries"):
        return

    ha = _ensure_module("homeassistant")
    _ensure_module("homeassistant.config_entries")
    _ensure_module("homeassistant.const")
    _ensure_module("homeassistant.core")
    _ensure_module("homeassistant.exceptions")
    helpers = _ensure_module("homeassistant.helpers")
    helpers_device = _ensure_module("homeassistant.helpers.device_registry")
    helpers_storage = _ensure_module("homeassistant.helpers.storage")
    helpers_entity = _ensure_module("homeassistant.helpers.entity_registry")
    components = _ensure_module("homeassistant.components")
    _ensure_module("homeassistant.components.bluetooth")
    frontend = _ensure_module("homeassistant.components.frontend")
    http = _ensure_module("homeassistant.components.http")
    lovelace = _ensure_module("homeassistant.components.lovelace")
    lovelace_resources = _ensure_module("homeassistant.components.lovelace.resources")
    helpers_event = _ensure_module("homeassistant.helpers.event")

    class _ConfigEntry:  # noqa: D401
        """Stub."""

    class _Platform:
        COVER = "cover"
        SELECT = "select"
        BUTTON = "button"
        LIGHT = "light"
        SENSOR = "sensor"

    class _HomeAssistant:  # noqa: D401
        """Stub."""

    class _CoreState:  # noqa: D401
        """Stub matching homeassistant.core.CoreState."""

        not_running = "not_running"
        running = "running"
        stopping = "stopping"
        final_write = "final_write"
        stopped = "stopped"

    class _Store:  # noqa: D401
        """Stub."""

        def __init__(self, *args, **kwargs) -> None:
            pass

    class _StaticPathConfig:  # noqa: D401
        """Stub matching homeassistant.components.http.StaticPathConfig."""

        def __init__(self, url_path, path, cache_headers=False) -> None:
            self.url_path = url_path
            self.path = path
            self.cache_headers = cache_headers

    class _ResourceStorageCollection:  # noqa: D401
        """Stub matching lovelace ResourceStorageCollection."""

        pass

    def _format_mac(value: str) -> str:
        text = value.strip().lower().replace("-", ":")
        if ":" not in text and len(text) == 12:
            text = ":".join(text[i : i + 2] for i in range(0, 12, 2))
        parts = text.split(":")
        if len(parts) != 6 or any(len(p) != 2 for p in parts):
            raise ValueError(value)
        return ":".join(parts)

    sys.modules["homeassistant.config_entries"].ConfigEntry = _ConfigEntry
    sys.modules["homeassistant.const"].Platform = _Platform
    sys.modules["homeassistant.const"].CONF_ADDRESS = "address"
    sys.modules["homeassistant.const"].CONF_NAME = "name"
    sys.modules["homeassistant.core"].HomeAssistant = _HomeAssistant
    sys.modules["homeassistant.core"].CoreState = _CoreState
    sys.modules["homeassistant.core"].Event = object
    sys.modules["homeassistant.core"].callback = lambda f: f
    sys.modules["homeassistant.const"].EVENT_HOMEASSISTANT_STARTED = (
        "homeassistant_started"
    )
    sys.modules["homeassistant.exceptions"].ConfigEntryNotReady = RuntimeError
    helpers_device.format_mac = _format_mac
    helpers_device.DeviceInfo = dict
    helpers_storage.Store = _Store
    helpers_entity.async_get = lambda hass: None
    helpers_entity.async_entries_for_config_entry = lambda registry, entry_id: []
    helpers_event.async_call_later = lambda hass, delay, action: None
    # 0.8.3+ no longer calls add_extra_js_url; keep stub for older import paths.
    frontend.add_extra_js_url = lambda hass, url: None
    http.StaticPathConfig = _StaticPathConfig
    lovelace_resources.ResourceStorageCollection = _ResourceStorageCollection
    helpers.device_registry = helpers_device
    helpers.storage = helpers_storage
    helpers.entity_registry = helpers_entity
    helpers.event = helpers_event
    ha.config_entries = sys.modules["homeassistant.config_entries"]
    ha.const = sys.modules["homeassistant.const"]
    ha.core = sys.modules["homeassistant.core"]
    ha.exceptions = sys.modules["homeassistant.exceptions"]
    ha.helpers = helpers
    ha.components = components
    components.frontend = frontend
    components.http = http
    components.lovelace = lovelace
    lovelace.resources = lovelace_resources
