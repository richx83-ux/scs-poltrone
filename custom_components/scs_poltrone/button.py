"""Button entities for SCS Poltrone memory recall."""

from __future__ import annotations

from dataclasses import dataclass
import logging

from bleak.exc import BleakError

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import SCSPoltroneConfigEntry
from .ble import SCSPoltroneClient
from .const import CTRL_MEMORY_1, CTRL_MEMORY_2
from .entity import SCSPoltroneEntity, async_device_name, async_entry_address

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class MemoryDesc:
    """A chair-side memory recall button."""

    key: str
    name: str
    ctrl: int


MEMORIES = (
    MemoryDesc("memory_1", "Memory 1", CTRL_MEMORY_1),
    MemoryDesc("memory_2", "Memory 2", CTRL_MEMORY_2),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SCSPoltroneConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up memory button entities."""
    client = entry.runtime_data
    address = async_entry_address(entry)
    name = async_device_name(entry)
    async_add_entities(
        SCSPoltroneMemoryButton(client, address, name, memory) for memory in MEMORIES
    )


class SCSPoltroneMemoryButton(SCSPoltroneEntity, ButtonEntity):
    """Recall a saved position stored on the chair."""

    def __init__(
        self,
        client: SCSPoltroneClient,
        address: str,
        device_name: str,
        memory: MemoryDesc,
    ) -> None:
        super().__init__(client, address, device_name)
        self._memory = memory
        self._attr_name = memory.name
        self._attr_unique_id = f"{address}_{memory.key}"

    async def async_press(self) -> None:
        """Send the memory recall command to the chair."""
        try:
            await self._client.async_send_ctrl(self._memory.ctrl)
        except BleakError as err:
            raise HomeAssistantError(f"Failed to recall {self.name}: {err}") from err
