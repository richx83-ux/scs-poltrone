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


def test_manifest_version_is_0_8_1() -> None:
    assert INTEGRATION_VERSION == "0.8.1"
    text = MANIFEST.read_text(encoding="utf-8")
    assert '"version": "0.8.1"' in text
    assert "lovelace" in text
    assert "frontend" in text
    assert "http" in text


def test_chair_card_bundle_exists_and_registers() -> None:
    assert WWW.is_dir()
    assert CARD.is_file()
    source = CARD.read_text(encoding="utf-8")
    assert 'const CARD_TYPE = "scs-poltrone-chair-card"' in source
    assert "customElements.define(CARD_TYPE" in source
    assert "customCards" in source
    assert "Memory 1" in source
    assert "cover_headrest" in source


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


def test_frontend_uses_storage_collection_and_static_paths() -> None:
    source = FRONTEND.read_text(encoding="utf-8")
    assert "async_register_static_paths" in source
    assert "StaticPathConfig" in source
    assert "ResourceStorageCollection" in source
    assert "async_create_item" in source
    assert '"res_type": "module"' in source
    assert "add_extra_js_url" in source
    assert "EVENT_HOMEASSISTANT_STARTED" in source
    # Confirm public API still exported for callers / tests.
    from custom_components.scs_poltrone import frontend as fe

    assert inspect.iscoroutinefunction(fe.async_register_frontend)
