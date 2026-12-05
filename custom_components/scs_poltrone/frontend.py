"""Register the bundled Lovelace chair card as a frontend resource."""

from __future__ import annotations

import logging
from pathlib import Path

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


async def async_register_frontend(hass: HomeAssistant) -> None:
    """Serve www/ and ensure the Lovelace module resource is present.

    Safe to call from both ``async_setup`` and ``async_setup_entry``. Static
    paths are registered once; the Lovelace module resource is re-checked so a
    config-entry reload after a HACS update still restores a missing resource
    without requiring a full Home Assistant restart of every panel.

    Intentionally does **not** call ``add_extra_js_url`` / ``extra_module_url``.
    Those load in parallel with the HA app entry and can define into the native
    ``customElements`` registry before the 2026.8+ scoped-registry polyfill
    swaps ``window.customElements`` (frontend#52960 / #54444). Lovelace
    dashboard resources are loaded by the app *after* the polyfill, so a
    single ``type: module`` resource is the reliable path.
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
    """Add or update the module in Lovelace storage; log guidance for YAML mode."""
    url = card_url_with_version()

    lovelace = hass.data.get("lovelace")
    if lovelace is None:
        _LOGGER.warning(
            "Lovelace not in hass.data; chair card static path is served at %s "
            "but no Dashboard Resource could be registered. Add a JavaScript "
            "Module resource manually, or ensure lovelace is enabled.",
            url,
        )
        return

    resources = getattr(lovelace, "resources", None)
    if resources is None and isinstance(lovelace, dict):
        resources = lovelace.get("resources")

    # Storage-mode dashboards need a Dashboard Resource (type: module).
    # Do not also call add_extra_js_url — that path races the scoped registry.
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

        current_kept = False
        for item in existing:
            item_url = str(item.get("url", ""))
            item_id = item.get("id")
            if item_id is None:
                continue

            if item_url == url and not current_kept:
                # Keep the first exact match; drop later duplicates.
                current_kept = True
                continue

            if item_url == url and current_kept:
                # Duplicate current-version entry — remove it.
                try:
                    await resources.async_delete_item(item_id)
                    _LOGGER.info("Removed duplicate Lovelace resource %s", item_id)
                except Exception:  # noqa: BLE001
                    _LOGGER.debug(
                        "Could not delete duplicate resource %s", item_id, exc_info=True
                    )
                continue

            # Stale version (?v=0.8.1, ?v=0.8.2, bare URL, &src=extra, …).
            if not current_kept:
                await resources.async_update_item(
                    item_id, {"res_type": "module", "url": url}
                )
                _LOGGER.info(
                    "Updated Lovelace resource %s: %s -> %s", item_id, item_url, url
                )
                current_kept = True
            else:
                try:
                    await resources.async_delete_item(item_id)
                    _LOGGER.info(
                        "Removed stale duplicate Lovelace resource %s (%s)",
                        item_id,
                        item_url,
                    )
                except Exception:  # noqa: BLE001
                    # If delete is unavailable, still rewrite to current URL.
                    await resources.async_update_item(
                        item_id, {"res_type": "module", "url": url}
                    )
                    _LOGGER.info(
                        "Rewrote stale Lovelace resource %s -> %s", item_id, url
                    )

        if not current_kept:
            await resources.async_create_item({"res_type": "module", "url": url})
            _LOGGER.info("Created Lovelace module resource %s", url)

        hass.data[_DATA_RESOURCE] = url
        return

    # YAML Lovelace mode (or unknown resource collection): cannot auto-write.
    hass.data[_DATA_RESOURCE] = url
    _LOGGER.info(
        "Lovelace is not storage-mode; add a module resource manually:\n"
        "  resources:\n"
        "    - url: %s\n"
        "      type: module\n"
        "(Static file is still served at %s — no extra_module_url, to avoid "
        "the HA 2026.8+ scoped customElements race.)",
        CARD_URL,
        url,
    )
