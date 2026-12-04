"""Register the bundled Lovelace chair card as a frontend resource."""

from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import async_call_later

from .const import DOMAIN
from .manifest_version import INTEGRATION_VERSION

_LOGGER = logging.getLogger(__name__)

WWW_DIR = Path(__file__).parent / "www"
URL_BASE = f"/{DOMAIN}"
CARD_FILENAME = "scs-poltrone-chair-card.js"
CARD_URL = f"{URL_BASE}/{CARD_FILENAME}"

_FRONTEND_REGISTERED = False


def card_url_with_version() -> str:
    """Cache-busted URL for the chair card module."""
    return f"{CARD_URL}?v={INTEGRATION_VERSION}"


async def async_register_frontend(hass: HomeAssistant) -> None:
    """Serve www/ and ensure the Lovelace module resource is present."""
    global _FRONTEND_REGISTERED
    if _FRONTEND_REGISTERED:
        return
    if not WWW_DIR.is_dir():
        _LOGGER.warning("Chair card www dir missing, skipping frontend: %s", WWW_DIR)
        return

    try:
        await hass.http.async_register_static_paths(
            [StaticPathConfig(URL_BASE, str(WWW_DIR), False)]
        )
    except RuntimeError:
        # Path already registered (reload / multi-entry).
        _LOGGER.debug("Static path already registered: %s", URL_BASE)

    url = card_url_with_version()
    await _async_register_lovelace_resource(hass, url)
    _FRONTEND_REGISTERED = True
    _LOGGER.info("SCS Poltrone chair card registered at %s", url)


async def _async_register_lovelace_resource(hass: HomeAssistant, url: str) -> None:
    """Add or update the module in Lovelace storage; fall back for YAML mode."""
    lovelace = hass.data.get("lovelace")
    if lovelace is None:
        _LOGGER.debug("Lovelace not ready yet; using extra JS URL only")
        add_extra_js_url(hass, url)
        return

    resources = getattr(lovelace, "resources", None)
    if resources is None and isinstance(lovelace, dict):
        resources = lovelace.get("resources")

    mode = getattr(lovelace, "mode", None)
    if mode is None and isinstance(lovelace, dict):
        mode = lovelace.get("mode")

    # Always load via extra JS so Chromecast/cached dashboards still see the card.
    add_extra_js_url(hass, url)

    if resources is None:
        return

    if mode != "storage":
        _LOGGER.debug(
            "Lovelace mode is %s — card served via extra JS; YAML users can add %s",
            mode,
            CARD_URL,
        )
        return

    async def _ensure(_now=None) -> None:
        loaded = getattr(resources, "loaded", True)
        if not loaded:
            async_call_later(hass, 2.0, _ensure)
            return
        try:
            await resources.async_get_info()
        except Exception:  # noqa: BLE001 — storage backends vary by HA version
            _LOGGER.debug("Could not force-load Lovelace resources", exc_info=True)

        existing = [
            item
            for item in resources.async_items()
            if str(item.get("url", "")).startswith(CARD_URL)
        ]
        for item in existing:
            if item.get("url") == url:
                return
            item_id = item.get("id")
            if item_id is not None and hasattr(resources, "async_update_item"):
                await resources.async_update_item(
                    item_id, {"res_type": "module", "url": url}
                )
                _LOGGER.debug("Updated Lovelace resource %s -> %s", item_id, url)
                return

        if hasattr(resources, "async_create_item"):
            await resources.async_create_item({"res_type": "module", "url": url})
            _LOGGER.debug("Created Lovelace resource %s", url)

    await _ensure()
