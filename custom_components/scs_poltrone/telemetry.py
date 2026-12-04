"""Motor telemetry parsing and state tracking."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from .const import (
    CTRL_ALL_CLOSE,
    CTRL_ALL_OPEN,
    CTRL_FOOTREST_DOWN,
    CTRL_FOOTREST_UP,
    CTRL_HEADREST_CLOSE,
    CTRL_HEADREST_OPEN,
    CTRL_LUMBAR_CLOSE,
    CTRL_LUMBAR_OPEN,
    CTRL_STOP,
)


class MotionState(StrEnum):
    """Best-known motor movement state."""

    OPENING = "opening"
    CLOSING = "closing"
    STOPPED = "stopped"
    UNKNOWN = "unknown"


@dataclass(slots=True)
class AxisState:
    """Current telemetry for one motion axis."""

    state: MotionState = MotionState.UNKNOWN
    source: str = "none"
    last_ctrl: int | None = None
    last_param: int | None = None
    last_notify_hex: str | None = None


AXES: tuple[str, ...] = ("all", "footrest", "headrest", "lumbar")


@dataclass(slots=True)
class TelemetryState:
    """Device-scoped movement telemetry model."""

    axes: dict[str, AxisState] = field(
        default_factory=lambda: {axis: AxisState() for axis in AXES}
    )
    last_notify_hex: str | None = None
    notify_frames_seen: int = 0
    absolute_position_supported: bool = False

    def update_from_notify(self, payload: bytes) -> bool:
        """Decode a notify payload and update axis states when recognized."""
        self.notify_frames_seen += 1
        frame_hex = payload.hex()
        self.last_notify_hex = frame_hex
        if len(payload) < 8:
            return False

        ctrl = payload[2] | (payload[3] << 8)
        param = int.from_bytes(payload[4:8], "little", signed=False)
        changed = False
        for axis, state in self._states_for_ctrl(ctrl):
            current = self.axes[axis]
            current.state = state
            current.source = "notify"
            current.last_ctrl = ctrl
            current.last_param = param
            current.last_notify_hex = frame_hex
            changed = True
        return changed

    def set_command_state(self, axis: str, state: MotionState, ctrl: int) -> None:
        """Fallback movement state based on sent command."""
        current = self.axes[axis]
        current.state = state
        current.source = "command"
        current.last_ctrl = ctrl

    def _states_for_ctrl(self, ctrl: int) -> list[tuple[str, MotionState]]:
        if ctrl == CTRL_STOP:
            return [(axis, MotionState.STOPPED) for axis in AXES]
        if ctrl == CTRL_ALL_OPEN:
            return [(axis, MotionState.OPENING) for axis in AXES]
        if ctrl == CTRL_ALL_CLOSE:
            return [(axis, MotionState.CLOSING) for axis in AXES]
        mapping: dict[int, tuple[str, MotionState]] = {
            CTRL_FOOTREST_UP: ("footrest", MotionState.OPENING),
            CTRL_FOOTREST_DOWN: ("footrest", MotionState.CLOSING),
            CTRL_HEADREST_OPEN: ("headrest", MotionState.OPENING),
            CTRL_HEADREST_CLOSE: ("headrest", MotionState.CLOSING),
            CTRL_LUMBAR_OPEN: ("lumbar", MotionState.OPENING),
            CTRL_LUMBAR_CLOSE: ("lumbar", MotionState.CLOSING),
        }
        if ctrl in mapping:
            axis, state = mapping[ctrl]
            return [(axis, state)]
        return []

    def axis_attributes(self, axis: str) -> dict[str, Any]:
        """Extra attributes for HA entities."""
        current = self.axes[axis]
        return {
            "telemetry_source": current.source,
            "last_ctrl": current.last_ctrl,
            "last_param": current.last_param,
            "last_notify_hex": current.last_notify_hex,
            "absolute_position_supported": self.absolute_position_supported,
        }
