"""Button entities for SCS Poltrone memory recall and shortcuts."""

from __future__ import annotations

from dataclasses import dataclass
import logging

from bleak.exc import BleakError

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import SCSPoltroneConfigEntry
from .const import CTRL_MEMORY_1, CTRL_MEMORY_2, CTRL_STOP, SHORTCUT_ACTIONS
from .device import ChairShortcut, SCSPoltroneDevice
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
    """Set up button entities on the primary chair radio."""
    device = entry.runtime_data
    entities: list[SCSPoltroneEntity] = [
        SCSPoltroneMemoryButton(device, memory) for memory in MEMORIES
    ]
    entities.extend(
        SCSPoltroneShortcutButton(device, shortcut) for shortcut in device.shortcuts
    )
    async_add_entities(entities)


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


class SCSPoltroneShortcutButton(SCSPoltroneEntity, ButtonEntity):
    """Run a configured motor action for a configured duration."""

    def __init__(self, device: SCSPoltroneDevice, shortcut: ChairShortcut) -> None:
        super().__init__(device, device.primary)
        self._shortcut = shortcut
        self._attr_name = shortcut.name
        self._attr_unique_id = f"{device.address}_shortcut_{shortcut.slot}"

    async def async_press(self) -> None:
        """Press shortcut: send start action, hold, then send stop."""
        ctrl = SHORTCUT_ACTIONS[self._shortcut.action]
        try:
            await self._client.async_pulse(
                ctrl, float(self._shortcut.duration), CTRL_STOP
            )
        except BleakError as err:
            raise HomeAssistantError(f"Failed to run {self.name}: {err}") from err
