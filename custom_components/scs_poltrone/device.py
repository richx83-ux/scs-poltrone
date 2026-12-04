"""Runtime device wrapper for a chair + optional accessory radio."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, CONF_NAME
from homeassistant.helpers.device_registry import DeviceInfo, format_mac

from .ble import SCSPoltroneClient
from .const import (
    CONF_LINKED_ADDRESS,
    CONF_MOTION_SECONDS,
    DEFAULT_MOTION_SECONDS,
    DOMAIN,
    MOTION_SECONDS_MAX,
    MOTION_SECONDS_MIN,
)
from .telemetry import TelemetryState


@dataclass(slots=True)
class SCSPoltroneDevice:
    """One HA device: primary chair MAC + optional linked accessory MAC."""

    primary: SCSPoltroneClient
    accessory: SCSPoltroneClient | None
    address: str
    linked_address: str | None
    name: str
    motion_seconds: int = DEFAULT_MOTION_SECONDS
    telemetry: TelemetryState = field(default_factory=TelemetryState)

    def __post_init__(self) -> None:
        self._listeners: list[Callable[[], None]] = []

    def register_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Register a callback invoked when telemetry changes."""
        self._listeners.append(listener)

        def _unsubscribe() -> None:
            if listener in self._listeners:
                self._listeners.remove(listener)

        return _unsubscribe

    def notify_listeners(self) -> None:
        """Notify all telemetry listeners."""
        for listener in tuple(self._listeners):
            listener()

    @property
    def device_info(self) -> DeviceInfo:
        """Device registry info spanning both radios when linked."""
        connections: set[tuple[str, str]] = {("mac", self.address)}
        if self.linked_address:
            connections.add(("mac", self.linked_address))
        model = "ECBLE sofa + accessory" if self.linked_address else "ECBLE sofa"
        return DeviceInfo(
            identifiers={(DOMAIN, self.address)},
            name=self.name,
            manufacturer="SCS Poltrone",
            model=model,
            connections=connections,
        )


def normalize_mac(value: str | None) -> str | None:
    """Normalize a MAC for comparisons (lower, colon-separated)."""
    if value in (None, "", "none", "None"):
        return None
    text = str(value).strip().replace("-", ":")
    # Allow bare 12-hex form
    if ":" not in text and len(text) == 12:
        text = ":".join(text[i : i + 2] for i in range(0, 12, 2))
    try:
        return format_mac(text)
    except ValueError:
        return format_mac(str(value).strip())


def entry_address(entry: ConfigEntry) -> str:
    """Normalized primary MAC."""
    return normalize_mac(entry.data[CONF_ADDRESS]) or format_mac(entry.data[CONF_ADDRESS])


def entry_linked_address(entry: ConfigEntry) -> str | None:
    """Optional accessory MAC from options or data."""
    raw = entry.options.get(CONF_LINKED_ADDRESS)
    if raw in (None, "", "none", "None"):
        raw = entry.data.get(CONF_LINKED_ADDRESS)
    linked = normalize_mac(raw if raw is None else str(raw))
    if not linked:
        return None
    primary = entry_address(entry)
    if linked == primary:
        return None
    return linked


def entry_name(entry: ConfigEntry) -> str:
    """Friendly chair name."""
    address = entry_address(entry)
    return (
        entry.options.get(CONF_NAME)
        or entry.data.get(CONF_NAME)
        or entry.title
        or address
    )


def entry_motion_seconds(entry: ConfigEntry) -> int:
    """Motor open/close transmit duration in seconds (options, then data, then default)."""
    raw = entry.options.get(CONF_MOTION_SECONDS)
    if raw in (None, ""):
        raw = entry.data.get(CONF_MOTION_SECONDS)
    try:
        value = int(raw) if raw not in (None, "") else DEFAULT_MOTION_SECONDS
    except (TypeError, ValueError):
        value = DEFAULT_MOTION_SECONDS
    return max(MOTION_SECONDS_MIN, min(MOTION_SECONDS_MAX, value))


def used_addresses(
    entries: list[ConfigEntry], *, skip_entry_id: str | None = None
) -> set[str]:
    """Primary + linked MACs already claimed by config entries."""
    used: set[str] = set()
    for entry in entries:
        if skip_entry_id and entry.entry_id == skip_entry_id:
            continue
        used.add(entry_address(entry))
        linked = entry_linked_address(entry)
        if linked:
            used.add(linked)
    return used
