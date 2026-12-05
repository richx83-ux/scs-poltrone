"""Frontend / chair-card packaging checks (no HA Core required)."""

from __future__ import annotations

import ast
import inspect
from pathlib import Path

from custom_components.scs_poltrone.manifest_version import INTEGRATION_VERSION


ROOT = Path(__file__).resolve().parents[1]
WWW = ROOT / "custom_components" / "scs_poltrone" / "www"
CARD = WWW / "scs-poltrone-chair-card.js"
MANIFEST = ROOT / "custom_components" / "scs_poltrone" / "manifest.json"
INIT = ROOT / "custom_components" / "scs_poltrone" / "__init__.py"
FRONTEND = ROOT / "custom_components" / "scs_poltrone" / "frontend.py"


def test_manifest_version_is_0_8_5() -> None:
    assert INTEGRATION_VERSION == "0.8.5"
    text = MANIFEST.read_text(encoding="utf-8")
    assert '"version": "0.8.5"' in text
    assert "lovelace" in text
    assert "frontend" in text
    assert "http" in text


def test_chair_card_bundle_exists_and_registers() -> None:
    assert WWW.is_dir()
    assert CARD.is_file()
    source = CARD.read_text(encoding="utf-8")
    assert 'const CARD_TYPE = "scs-poltrone-chair-card"' in source
    assert "customElements.define" in source or "registry.define" in source
    assert "customCards" in source
    assert "Memory 1" in source
    assert "cover_headrest" in source
    assert "shortcut_1" in source
    assert 'data-action="shortcut"' in source
    assert "class=\"shortcuts\"" in source or "class='shortcuts'" in source or "shortcuts" in source
    assert "fillShortcutSlots" in source
    # Service calls use HA target (entity_id in 4th arg), not only service_data
    assert "callService(domain, service, serviceData, { entity_id: entityId })" in source
    assert "_patchDynamic" in source
    # Contour hotspots (paths), not schematic teal rect boxes
    assert 'class="hotspot"' in source
    assert "<rect class=\"hotspot\"" not in source
    assert 'data-zone="headrest"' in source
    assert "leatherMain" in source
    # multiple-entity-row-style scoped-registry self-heal (HA 2026.8+)
    assert "registryAtLoad" in source
    assert "defineElement" in source
    assert 'whenDefined("home-assistant")' in source
    assert "ha-boot signal" in source
    assert "fallback poll" in source
    assert "0.8.5" in source
    # Keep Lovelace-only registration contract in the card comments
    assert "add_extra_js_url" in source


def test_frontend_module_exports_url() -> None:
    from custom_components.scs_poltrone.frontend import CARD_URL, card_url_with_version

    assert CARD_URL == "/scs_poltrone/scs-poltrone-chair-card.js"
    assert card_url_with_version() == (
        f"/scs_poltrone/scs-poltrone-chair-card.js?v={INTEGRATION_VERSION}"
    )


def test_frontend_registers_from_setup_and_setup_entry() -> None:
    init_src = INIT.read_text(encoding="utf-8")
    assert "await async_register_frontend(hass)" in init_src
    tree = ast.parse(init_src)
    setup_calls = 0
    setup_entry_calls = 0
    for node in tree.body:
        if not isinstance(node, ast.AsyncFunctionDef):
            continue
        calls = [
            n
            for n in ast.walk(node)
            if isinstance(n, ast.Await)
            and isinstance(n.value, ast.Call)
            and isinstance(n.value.func, ast.Name)
            and n.value.func.id == "async_register_frontend"
        ]
        if node.name == "async_setup":
            setup_calls = len(calls)
        if node.name == "async_setup_entry":
            setup_entry_calls = len(calls)
    assert setup_calls == 1
    assert setup_entry_calls == 1


def test_frontend_lovelace_only_no_extra_js() -> None:
    """Aggressive 0.8.3: Lovelace module resource only — no add_extra_js_url race."""
    source = FRONTEND.read_text(encoding="utf-8")
    assert "async_register_static_paths" in source
    assert "StaticPathConfig" in source
    assert "ResourceStorageCollection" in source
    assert "async_create_item" in source
    assert '"res_type": "module"' in source
    assert "EVENT_HOMEASSISTANT_STARTED" in source
    assert "async_delete_item" in source  # dedupe stale ?v=0.8.1 entries
    # Must NOT import/call add_extra_js_url — that races the scoped registry.
    assert "from homeassistant.components.frontend import" not in source
    assert "add_extra_js_url(" not in source
    assert "card_extra_url_with_version" not in source
    assert "def card_extra_url_with_version" not in source
    from custom_components.scs_poltrone import frontend as fe

    assert inspect.iscoroutinefunction(fe.async_register_frontend)
    assert not hasattr(fe, "card_extra_url_with_version")
