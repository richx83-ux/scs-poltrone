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
    CTRL_RGB_APPLY,
    CTRL_RGB_SET,
    CTRL_STOP,
)
from custom_components.scs_poltrone.protocol import (
    encode_control,
    encode_handshake,
    pack_rgb_param,
    pack_rgb_param_alt,
)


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


def test_rgb_param_packing() -> None:
    # red 0xCC0000 at brightness 0x1E -> 0xCC00001E
    assert pack_rgb_param((204, 0, 0), 30) == 0xCC00001E
    # blue 0x0000CC at brightness 0xC8 -> 0x0000CCC8
    assert pack_rgb_param((0, 0, 204), 200) == 0x0000CCC8
    # alt wire [br][R][G][B]
    assert pack_rgb_param_alt((255, 0, 0), 200) == 0x0000FFC8
    assert pack_rgb_param_alt((0, 255, 0), 200) == 0x00FF00C8


def test_rgb_set_packet() -> None:
    param = pack_rgb_param((204, 0, 0), 30)
    assert encode_control(0x10, CTRL_RGB_SET, param).hex() == "100142101e0000cc"
    assert encode_control(0x11, CTRL_RGB_APPLY, param).hex() == "110143101e0000cc"
    blue = pack_rgb_param((0, 0, 204), 200)
    assert encode_control(0x12, CTRL_RGB_SET, blue).hex() == "12014210c8cc0000"
