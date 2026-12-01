"""Unit tests for Poltrone packet encoding."""

from custom_components.scs_poltrone.const import (
    CTRL_ALL_CLOSE,
    CTRL_ALL_OPEN,
    CTRL_FOOTREST_DOWN,
    CTRL_FOOTREST_UP,
    CTRL_MASSAGE_1,
    CTRL_MASSAGE_OFF,
    CTRL_MEMORY_1,
    CTRL_MEMORY_2,
    CTRL_STOP,
)
from custom_components.scs_poltrone.protocol import encode_control, encode_handshake


def test_all_open_packet() -> None:
    assert encode_control(0x43, CTRL_ALL_OPEN).hex() == "4301100100000000"


def test_all_close_packet() -> None:
    assert encode_control(0x50, CTRL_ALL_CLOSE).hex() == "5001110100000000"


def test_stop_packet() -> None:
    assert encode_control(0x51, CTRL_STOP).hex() == "5101010000000000"


def test_footrest_packets() -> None:
    assert encode_control(0xB5, CTRL_FOOTREST_UP).hex() == "b501090100000000"
    assert encode_control(0xB3, CTRL_FOOTREST_DOWN).hex() == "b3010a0100000000"


def test_massage_packets() -> None:
    assert encode_control(0x18, CTRL_MASSAGE_1).hex() == "1801220200000000"
    assert encode_control(0x17, CTRL_MASSAGE_OFF).hex() == "1701200200000000"


def test_memory_packets() -> None:
    assert encode_control(0x20, CTRL_MEMORY_1).hex() == "20012a0200000000"
    assert encode_control(0x21, CTRL_MEMORY_2).hex() == "2101280200000000"


def test_handshake_packet() -> None:
    assert encode_handshake(0x41).hex() == "4103000000000000"
