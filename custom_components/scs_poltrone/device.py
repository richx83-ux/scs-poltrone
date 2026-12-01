"""Runtime device wrapper for a chair + optional accessory radio."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, CONF_NAME
from homeassistant.helpers.device_registry import DeviceInfo, format_mac

from .ble import SCSPoltroneClient
from .const import CONF_LINKED_ADDRESS, DOMAIN


@dataclass(slots=True)
class SCSPoltroneDevice:
    """One HA device: primary chair MAC + optional linked accessory MAC."""

    primary: SCSPoltroneClient
    accessory: SCSPoltroneClient | None
    address: str
    linked_address: str | None
    name: str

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


def entry_address(entry: ConfigEntry) -> str:
    """Normalized primary MAC."""
    return format_mac(entry.data[CONF_ADDRESS])


def entry_linked_address(entry: ConfigEntry) -> str | None:
    """Optional accessory MAC from options or data."""
    raw = entry.options.get(CONF_LINKED_ADDRESS)
    if raw in (None, "", "none"):
        raw = entry.data.get(CONF_LINKED_ADDRESS)
    if raw in (None, "", "none"):
        return None
    linked = format_mac(str(raw))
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


def used_addresses(entries: list[ConfigEntry], *, skip_entry_id: str | None = None) -> set[str]:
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
