"""Select entities for massage and heat."""

from __future__ import annotations

from dataclasses import dataclass
import logging

from bleak.exc import BleakError

from homeassistant.components.select import SelectEntity
from homeassistant.const import CONF_ADDRESS, CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo, format_mac
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import SCSPoltroneConfigEntry
from .ble import SCSPoltroneClient
from .const import DOMAIN, HEAT_OPTIONS, MASSAGE_OPTIONS

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class ModeDesc:
    """A discrete mode selector."""

    key: str
    name: str
    options: dict[str, int]


MODES = (
    ModeDesc("massage", "Massage", MASSAGE_OPTIONS),
    ModeDesc("heat", "Heat", HEAT_OPTIONS),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SCSPoltroneConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up select entities."""
    client = entry.runtime_data
    address = format_mac(entry.data[CONF_ADDRESS])
    name = entry.data.get(CONF_NAME) or address
    async_add_entities(SCSPoltroneSelect(client, address, name, mode) for mode in MODES)


class SCSPoltroneSelect(SelectEntity):
    """Select a massage or heat level."""

    _attr_has_entity_name = True
    _attr_current_option = "off"

    def __init__(
        self,
        client: SCSPoltroneClient,
        address: str,
        device_name: str,
        mode: ModeDesc,
    ) -> None:
        self._client = client
        self._mode = mode
        self._attr_name = mode.name
        self._attr_unique_id = f"{address}_{mode.key}"
        self._attr_options = list(mode.options.keys())
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, address)},
            name=device_name,
            manufacturer="SCS Poltrone",
            model="ECBLE sofa",
            connections={("mac", address)},
        )

    async def async_select_option(self, option: str) -> None:
        """Apply the selected level."""
        ctrl = self._mode.options[option]
        try:
            await self._client.async_send_ctrl(ctrl)
        except BleakError as err:
            raise HomeAssistantError(
                f"Failed to set {self.name} to {option}: {err}"
            ) from err
        self._attr_current_option = option
        self.async_write_ha_state()
