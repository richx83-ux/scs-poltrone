"""Unit tests for shared shortcut parsing."""

from custom_components.scs_poltrone.shortcuts import parse_shortcuts, shortcuts_to_storage


def test_parse_shortcuts_valid() -> None:
    shortcuts = parse_shortcuts(
        [
            {"name": "Nap", "action": "all_open", "duration": 15},
            {"name": "Sit", "action": "all_close", "duration": 10},
        ]
    )
    assert len(shortcuts) == 2
    assert shortcuts[0].slot == 1
    assert shortcuts[0].name == "Nap"
    assert shortcuts[0].action == "all_open"
    assert shortcuts[0].duration == 15
    assert shortcuts[1].slot == 2


def test_parse_shortcuts_skips_invalid() -> None:
    shortcuts = parse_shortcuts(
        [
            {"name": "", "action": "all_open", "duration": 5},
            {"name": "Bad", "action": "not_real", "duration": 5},
            {"name": "Ok", "action": "footrest_up", "duration": 99},
            "nope",
        ]
    )
    assert len(shortcuts) == 1
    assert shortcuts[0].name == "Ok"
    assert shortcuts[0].duration == 30  # clamped


def test_shortcuts_roundtrip() -> None:
    raw = [{"name": "Up", "action": "headrest_open", "duration": 8}]
    parsed = parse_shortcuts(raw)
    stored = shortcuts_to_storage(parsed)
    assert stored == [{"name": "Up", "action": "headrest_open", "duration": 8}]
