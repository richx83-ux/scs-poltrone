"""Frontend / chair-card packaging checks (no HA Core required)."""

from __future__ import annotations

from pathlib import Path

from custom_components.scs_poltrone.manifest_version import INTEGRATION_VERSION


ROOT = Path(__file__).resolve().parents[1]
WWW = ROOT / "custom_components" / "scs_poltrone" / "www"
CARD = WWW / "scs-poltrone-chair-card.js"
MANIFEST = ROOT / "custom_components" / "scs_poltrone" / "manifest.json"


def test_manifest_version_is_0_8_0() -> None:
    assert INTEGRATION_VERSION == "0.8.0"
    text = MANIFEST.read_text(encoding="utf-8")
    assert '"version": "0.8.0"' in text
    assert "lovelace" in text
    assert "frontend" in text


def test_chair_card_bundle_exists_and_registers() -> None:
    assert WWW.is_dir()
    assert CARD.is_file()
    source = CARD.read_text(encoding="utf-8")
    assert "scs-poltrone-chair-card" in source
    assert "customCards" in source
    assert "Memory 1" in source
    assert "cover_headrest" in source


def test_frontend_module_exports_url() -> None:
    from custom_components.scs_poltrone.frontend import CARD_URL, card_url_with_version

    assert CARD_URL == "/scs_poltrone/scs-poltrone-chair-card.js"
    assert card_url_with_version().endswith(f"?v={INTEGRATION_VERSION}")
