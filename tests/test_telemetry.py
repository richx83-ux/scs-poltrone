"""Tests for motor telemetry parsing/state."""

from custom_components.scs_poltrone.const import (
    CTRL_FOOTREST_UP,
    CTRL_HEADREST_CLOSE,
    CTRL_STOP,
)
from custom_components.scs_poltrone.protocol import encode_control
from custom_components.scs_poltrone.telemetry import MotionState, TelemetryState


def test_notify_updates_axis_state() -> None:
    telemetry = TelemetryState()
    changed = telemetry.update_from_notify(encode_control(0x44, CTRL_FOOTREST_UP))
    assert changed is True
    assert telemetry.axes["footrest"].state == MotionState.OPENING
    assert telemetry.axes["footrest"].source == "notify"
    assert telemetry.axes["footrest"].last_ctrl == CTRL_FOOTREST_UP


def test_notify_stop_updates_all_axes() -> None:
    telemetry = TelemetryState()
    telemetry.update_from_notify(encode_control(0x44, CTRL_HEADREST_CLOSE))
    telemetry.update_from_notify(encode_control(0x45, CTRL_STOP))
    assert telemetry.axes["headrest"].state == MotionState.STOPPED
    assert telemetry.axes["footrest"].state == MotionState.STOPPED
    assert telemetry.axes["lumbar"].state == MotionState.STOPPED


def test_unknown_notify_keeps_state() -> None:
    telemetry = TelemetryState()
    changed = telemetry.update_from_notify(bytes.fromhex("0102aabbccddeeff"))
    assert changed is False
    assert telemetry.notify_frames_seen == 1
    assert telemetry.axes["headrest"].state == MotionState.UNKNOWN
