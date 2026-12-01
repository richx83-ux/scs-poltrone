"""SCS Poltrone BLE packet encoding."""

from __future__ import annotations

from .const import CMD_TYPE_CONTROL, CMD_TYPE_HANDSHAKE


def encode_packet(seq: int, cmd_type: int, ctrl: int, param: int = 0) -> bytes:
    """Build an 8-byte Poltrone control frame.

    Layout: [seq][type][ctrl_lo][ctrl_hi][param0][param1][param2][param3]
    """
    return bytes(
        (
            seq & 0xFF,
            cmd_type & 0xFF,
            ctrl & 0xFF,
            (ctrl >> 8) & 0xFF,
            param & 0xFF,
            (param >> 8) & 0xFF,
            (param >> 16) & 0xFF,
            (param >> 24) & 0xFF,
        )
    )


def encode_control(seq: int, ctrl: int, param: int = 0, cmd_type: int = CMD_TYPE_CONTROL) -> bytes:
    """Encode a control command (default type=1; accessory channel often type=9)."""
    return encode_packet(seq, cmd_type, ctrl, param)


def encode_handshake(seq: int) -> bytes:
    """Encode a type=3 handshake/setup frame (ctrl=0)."""
    return encode_packet(seq, CMD_TYPE_HANDSHAKE, 0, 0)


def pack_rgb_param(rgb: tuple[int, int, int], brightness: int) -> int:
    """Pack NewRGB / RGB1 param: wire bytes [br][B][G][R] == (rgb24 << 8) | br."""
    r, g, b = (max(0, min(255, c)) for c in rgb)
    bright = max(0, min(255, brightness))
    color = (r << 16) | (g << 8) | b
    return ((color & 0xFFFFFF) << 8) | bright


def pack_rgb_param_alt(rgb: tuple[int, int, int], brightness: int) -> int:
    """Alternate pack: wire bytes [br][R][G][B]."""
    r, g, b = (max(0, min(255, c)) for c in rgb)
    bright = max(0, min(255, brightness))
    return bright | (r << 8) | (g << 16) | (b << 24)
