"""Register the bundled Lovelace chair card as a frontend resource."""

from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.components.lovelace.resources import ResourceStorageCollection
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CoreState, Event, HomeAssistant, callback

from .const import DOMAIN
from .manifest_version import INTEGRATION_VERSION

_LOGGER = logging.getLogger(__name__)

WWW_DIR = Path(__file__).parent / "www"
URL_BASE = f"/{DOMAIN}"
CARD_FILENAME = "scs-poltrone-chair-card.js"
CARD_URL = f"{URL_BASE}/{CARD_FILENAME}"

_DATA_STATIC = f"{DOMAIN}_frontend_static"
_DATA_RESOURCE = f"{DOMAIN}_frontend_resource"
_DATA_STARTED_LISTENER = f"{DOMAIN}_frontend_started_listener"


def card_url_with_version() -> str:
    """Cache-busted URL for the Lovelace dashboard resource (module)."""
    return f"{CARD_URL}?v={INTEGRATION_VERSION}"


def card_extra_url_with_version() -> str:
    """Cache-busted URL for ``add_extra_js_url`` / ``extra_module_url``.

    Uses a distinct query string from :func:`card_url_with_version` so the
    browser re-evaluates the module if both the Lovelace resource and the
    extra-module path load it. Same-URL double loads are a no-op and leave a
    pre-polyfill ``customElements.define`` stuck in the native registry
    (HA frontend#52960).
    """
    return f"{CARD_URL}?v={INTEGRATION_VERSION}&src=extra"


async def async_register_frontend(hass: HomeAssistant) -> None:
    """Serve www/ and ensure the Lovelace module resource is present.

    Safe to call from both ``async_setup`` and ``async_setup_entry``. Static
    paths are registered once; the Lovelace module resource is re-checked so a
    config-entry reload after a HACS update still restores a missing resource
    without requiring a full Home Assistant restart of every panel.
    """
    if not WWW_DIR.is_dir():
        _LOGGER.warning("Chair card www dir missing, skipping frontend: %s", WWW_DIR)
        return

    await _async_register_static_path(hass)

    # Lovelace resources may not be fully loadable until HA has started.
    if hass.state != CoreState.running:
        if not hass.data.get(_DATA_STARTED_LISTENER):

            @callback
            def _on_started(_event: Event) -> None:
                hass.data.pop(_DATA_STARTED_LISTENER, None)
                hass.async_create_task(_async_register_lovelace_resource(hass))

            hass.data[_DATA_STARTED_LISTENER] = hass.bus.async_listen_once(
                EVENT_HOMEASSISTANT_STARTED, _on_started
            )
        # Extra module only (distinct URL). Lovelace resource is ensured after start.
        add_extra_js_url(hass, card_extra_url_with_version())
        return

    await _async_register_lovelace_resource(hass)


async def _async_register_static_path(hass: HomeAssistant) -> None:
    """Expose ``www/`` under ``/scs_poltrone/`` (idempotent)."""
    if hass.data.get(_DATA_STATIC):
        return
    try:
        await hass.http.async_register_static_paths(
            [
                # Prefer exact file URL (RecipeCards / browser_mod style) plus
                # directory prefix so /scs_poltrone/<file> keeps working.
                StaticPathConfig(CARD_URL, str(WWW_DIR / CARD_FILENAME), False),
                StaticPathConfig(URL_BASE, str(WWW_DIR), False),
            ]
        )
    except RuntimeError as err:
        # Path already registered (reload / multi-entry / prior setup).
        _LOGGER.debug("Static path already registered (%s): %s", URL_BASE, err)
    except Exception:  # noqa: BLE001 — never block integration setup on frontend
        _LOGGER.exception(
            "Failed to register chair card static path %s (card URL may 404)",
            CARD_URL,
        )
        return
    hass.data[_DATA_STATIC] = True


async def _async_register_lovelace_resource(hass: HomeAssistant) -> None:
    """Add or update the module in Lovelace storage; fall back for YAML mode."""
    url = card_url_with_version()
    extra_url = card_extra_url_with_version()

    lovelace = hass.data.get("lovelace")
    if lovelace is None:
        _LOGGER.warning(
            "Lovelace not in hass.data; serving chair card via extra JS only (%s)",
            extra_url,
        )
        add_extra_js_url(hass, extra_url)
        return

    resources = getattr(lovelace, "resources", None)
    if resources is None and isinstance(lovelace, dict):
        resources = lovelace.get("resources")

    # Storage-mode dashboards need a Dashboard Resource (type: module).
    # add_extra_js_url alone does not appear under Settings → Dashboards →
    # Resources and is not enough for Chromecast / some cached panels.
    if isinstance(resources, ResourceStorageCollection):
        try:
            await resources.async_get_info()
        except Exception:  # noqa: BLE001 — storage backends vary by HA version
            _LOGGER.debug("Could not force-load Lovelace resources", exc_info=True)

        existing = [
            item
            for item in resources.async_items()
            if str(item.get("url", "")).startswith(CARD_URL)
        ]
        updated = False
        for item in existing:
            if item.get("url") == url:
                updated = True
                break
            item_id = item.get("id")
            if item_id is not None:
                await resources.async_update_item(
                    item_id, {"res_type": "module", "url": url}
                )
                _LOGGER.info("Updated Lovelace resource %s -> %s", item_id, url)
                updated = True
                break

        if not updated:
            await resources.async_create_item({"res_type": "module", "url": url})
            _LOGGER.info("Created Lovelace module resource %s", url)

        # Distinct query vs the dashboard resource so both paths can evaluate
        # the module (same URL would be a browser module cache no-op).
        add_extra_js_url(hass, extra_url)
        hass.data[_DATA_RESOURCE] = url
        return

    # YAML Lovelace mode (or unknown resource collection): global extra JS.
    add_extra_js_url(hass, extra_url)
    hass.data[_DATA_RESOURCE] = extra_url
    _LOGGER.info(
        "Lovelace is not storage-mode; chair card served via extra JS at %s "
        "(YAML users can also add resources: url %s type module)",
        extra_url,
        CARD_URL,
    )
