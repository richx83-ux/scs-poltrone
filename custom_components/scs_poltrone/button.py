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
from .const import CTRL_MEMORY_1, CTRL_MEMORY_2
from .device import SCSPoltroneDevice
from .entity import SCSPoltroneEntity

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
    """Set up memory button entities on the primary chair radio."""
    device = entry.runtime_data
    async_add_entities(
        SCSPoltroneMemoryButton(device, memory) for memory in MEMORIES
    )


class SCSPoltroneMemoryButton(SCSPoltroneEntity, ButtonEntity):
    """Recall a saved position stored on the chair."""

    def __init__(self, device: SCSPoltroneDevice, memory: MemoryDesc) -> None:
        super().__init__(device, device.primary)
        self._memory = memory
        self._attr_name = memory.name
        self._attr_unique_id = f"{device.address}_{memory.key}"

    async def async_press(self) -> None:
        """Send the memory recall command to the chair."""
        try:
            await self._client.async_send_ctrl(self._memory.ctrl)
        except BleakError as err:
            raise HomeAssistantError(f"Failed to recall {self.name}: {err}") from err
