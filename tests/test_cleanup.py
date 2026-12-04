"""Tests for legacy telemetry and RGB unique-id matching."""

from custom_components.scs_poltrone.cleanup import (
    is_legacy_telemetry_unique_id,
    is_rgb_unique_id,
    legacy_telemetry_unique_ids,
    rgb_unique_id,
)


def test_legacy_telemetry_unique_ids() -> None:
    address = "aa:bb:cc:dd:ee:ff"
    ids = legacy_telemetry_unique_ids(address)
    assert f"{address}_all_motion" in ids
    assert f"{address}_footrest_motion" in ids
    assert f"{address}_headrest_motion" in ids
    assert f"{address}_lumbar_motion" in ids
    assert f"{address}_telemetry_capability" in ids
    # Live motor covers must not be treated as telemetry leftovers.
    assert f"{address}_all" not in ids
    assert f"{address}_rgb" not in ids


def test_is_legacy_telemetry_unique_id() -> None:
    assert is_legacy_telemetry_unique_id("aa:bb:cc:dd:ee:ff_all_motion")
    assert is_legacy_telemetry_unique_id("aa:bb:cc:dd:ee:ff_telemetry_capability")
    assert not is_legacy_telemetry_unique_id("aa:bb:cc:dd:ee:ff_all")
    assert not is_legacy_telemetry_unique_id("aa:bb:cc:dd:ee:ff_memory_1")
    assert not is_legacy_telemetry_unique_id("aa:bb:cc:dd:ee:ff_shortcut_1")


def test_rgb_unique_id() -> None:
    address = "aa:bb:cc:dd:ee:ff"
    assert rgb_unique_id(address) == f"{address}_rgb"
    assert is_rgb_unique_id(f"{address}_rgb")
    assert not is_rgb_unique_id(f"{address}_all")
    assert not is_rgb_unique_id(f"{address}_memory_1")
    assert not is_rgb_unique_id(f"{address}_shortcut_1")
    assert not is_rgb_unique_id(f"{address}_all_motion")
