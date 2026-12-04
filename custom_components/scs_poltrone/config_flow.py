"""Config flow for SCS Poltrone."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components.bluetooth import (
    BluetoothServiceInfoBleak,
    async_discovered_service_info,
)
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_ADDRESS, CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import format_mac

from .const import (
    CONF_LINKED_ADDRESS,
    CONF_MOTION_SECONDS,
    CONF_SHORTCUTS,
    DOMAIN,
    LOCAL_NAME_STARTSWITH,
    MOTION_SECONDS_MAX,
    MOTION_SECONDS_MIN,
    SHORTCUT_ACTION_LABELS,
    SHORTCUT_DURATION_DEFAULT,
    SHORTCUT_DURATION_MAX,
    SHORTCUT_DURATION_MIN,
    SHORTCUTS_MAX,
    SERVICE_UUID,
)
from .device import (
    ChairShortcut,
    entry_address,
    entry_linked_address,
    entry_motion_seconds,
    entry_name,
    normalize_mac,
    used_addresses,
)
from .shortcuts import async_get_shortcuts_store

LINKED_NONE = "none"


def _matches(info: BluetoothServiceInfoBleak) -> bool:
    name = (info.name or "").upper()
    if name.startswith(LOCAL_NAME_STARTSWITH):
        return True
    service_uuids = {u.lower() for u in (info.service_uuids or [])}
    return SERVICE_UUID in service_uuids


def _discovered_map(hass: HomeAssistant) -> dict[str, BluetoothServiceInfoBleak]:
    found: dict[str, BluetoothServiceInfoBleak] = {}
    for info in async_discovered_service_info(hass, connectable=True):
        if _matches(info):
            address = normalize_mac(info.address) or format_mac(info.address)
            found[address] = info
    return found


def _claimed_addresses(flow: ConfigFlow) -> set[str]:
    """All primary + linked MACs for this domain."""
    return used_addresses(flow._async_current_entries())  # noqa: SLF001


class SCSPoltroneConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for SCS Poltrone.

    Each chair is its own config entry (unique_id = primary MAC). An optional
    linked accessory MAC (RGB / extras) is attached later via options and
    stays on the same HA device — and must not be addable as another chair.
    """

    VERSION = 4

    def __init__(self) -> None:
        self._discovery: BluetoothServiceInfoBleak | None = None
        self._discovered: dict[str, BluetoothServiceInfoBleak] = {}
        self._address: str | None = None
        self._default_name: str | None = None

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow for name, linked MAC, and motor pulse duration."""
        return SCSPoltroneOptionsFlow()

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> ConfigFlowResult:
        """Handle Bluetooth discovery."""
        if not _matches(discovery_info):
            return self.async_abort(reason="not_supported")

        address = normalize_mac(discovery_info.address) or format_mac(
            discovery_info.address
        )
        if address in _claimed_addresses(self):
            # Already a chair primary or a linked accessory on another chair.
            return self.async_abort(reason="already_configured")

        await self.async_set_unique_id(address)
        self._abort_if_unique_id_configured()
        self._discovery = discovery_info
        self._address = address
        self._default_name = discovery_info.name or discovery_info.address
        self.context["title_placeholders"] = {"name": self._default_name}
        return await self.async_step_bluetooth_confirm()

    async def async_step_bluetooth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm a discovered device and set a friendly name."""
        assert self._address is not None
        default_name = self._default_name or self._address

        if user_input is not None:
            if self._address in _claimed_addresses(self):
                return self.async_abort(reason="already_configured")
            name = (user_input.get(CONF_NAME) or "").strip() or default_name
            return self.async_create_entry(
                title=name,
                data={CONF_ADDRESS: self._address, CONF_NAME: name},
            )

        return self.async_show_form(
            step_id="bluetooth_confirm",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_NAME, default=default_name): str,
                }
            ),
            description_placeholders={
                "name": default_name,
                "address": self._address,
            },
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle a flow initialized by the user — pick a chair."""
        errors: dict[str, str] = {}
        claimed = _claimed_addresses(self)

        # Rebuild every time so a newly linked accessory disappears immediately.
        self._discovered = {
            address: info
            for address, info in _discovered_map(self.hass).items()
            if address not in claimed
        }

        if user_input is not None:
            address = normalize_mac(user_input[CONF_ADDRESS]) or format_mac(
                user_input[CONF_ADDRESS]
            )
            if address in claimed:
                errors[CONF_ADDRESS] = "address_in_use"
            else:
                await self.async_set_unique_id(address, raise_on_progress=False)
                self._abort_if_unique_id_configured()
                self._address = address
                if address in self._discovered:
                    info = self._discovered[address]
                    self._default_name = info.name or address
                else:
                    self._default_name = address
                return await self.async_step_name()

        if not self._discovered and not errors:
            return await self.async_step_manual()

        schema_devices = {
            addr: f"{info.name or 'ECBLE'} ({addr})"
            for addr, info in self._discovered.items()
        }
        if not schema_devices:
            return await self.async_step_manual()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {vol.Required(CONF_ADDRESS): vol.In(schema_devices)}
            ),
            errors=errors,
        )

    async def async_step_name(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Assign a friendly name after selecting a discovered chair."""
        assert self._address is not None
        default_name = self._default_name or self._address

        if user_input is not None:
            if self._address in _claimed_addresses(self):
                return self.async_abort(reason="already_configured")
            name = (user_input.get(CONF_NAME) or "").strip() or default_name
            return self.async_create_entry(
                title=name,
                data={CONF_ADDRESS: self._address, CONF_NAME: name},
            )

        return self.async_show_form(
            step_id="name",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_NAME, default=default_name): str,
                }
            ),
            description_placeholders={
                "address": self._address,
                "name": default_name,
            },
        )

    async def async_step_manual(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manual address entry when nothing is discovered."""
        errors: dict[str, str] = {}
        if user_input is not None:
            address = normalize_mac(user_input[CONF_ADDRESS]) or format_mac(
                user_input[CONF_ADDRESS]
            )
            if address in _claimed_addresses(self):
                errors[CONF_ADDRESS] = "address_in_use"
            else:
                await self.async_set_unique_id(address, raise_on_progress=False)
                self._abort_if_unique_id_configured()
                name = (user_input.get(CONF_NAME) or "").strip() or address
                return self.async_create_entry(
                    title=name,
                    data={CONF_ADDRESS: address, CONF_NAME: name},
                )

        return self.async_show_form(
            step_id="manual",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_ADDRESS): str,
                    vol.Optional(CONF_NAME): str,
                }
            ),
            errors=errors,
        )


class SCSPoltroneOptionsFlow(OptionsFlow):
    """Rename a chair, link an accessory MAC, motor pulse, and shared shortcuts."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage options for an existing chair."""
        entry = self.config_entry
        address = entry_address(entry)
        current_name = entry_name(entry)
        current_linked = entry_linked_address(entry) or LINKED_NONE
        current_motion = entry_motion_seconds(entry)
        store = await async_get_shortcuts_store(self.hass)
        current_shortcuts = store.shortcuts

        claimed = used_addresses(
            list(self.hass.config_entries.async_entries(DOMAIN)),
            skip_entry_id=entry.entry_id,
        )
        discovered = _discovered_map(self.hass)

        choices: dict[str, str] = {LINKED_NONE: "None (chair radio only)"}
        if current_linked != LINKED_NONE:
            choices[current_linked] = f"Current ({current_linked})"

        for addr, info in discovered.items():
            if addr == address or addr in claimed:
                continue
            choices[addr] = f"{info.name or 'ECBLE'} ({addr})"

        if user_input is not None:
            name = (user_input.get(CONF_NAME) or "").strip() or address
            manual = (user_input.get("linked_address_manual") or "").strip()
            linked_raw = manual or user_input.get(CONF_LINKED_ADDRESS, LINKED_NONE)
            if linked_raw in (None, "", LINKED_NONE):
                linked: str | None = None
            else:
                linked = normalize_mac(str(linked_raw))
                if linked == address:
                    linked = None
                elif linked and linked in claimed:
                    return self.async_show_form(
                        step_id="init",
                        data_schema=self._schema(
                            current_name,
                            current_linked,
                            current_motion,
                            current_shortcuts,
                            choices,
                        ),
                        errors={CONF_LINKED_ADDRESS: "address_in_use"},
                        description_placeholders={"address": address},
                    )

            try:
                motion_seconds = int(user_input.get(CONF_MOTION_SECONDS, current_motion))
            except (TypeError, ValueError):
                motion_seconds = current_motion
            motion_seconds = max(
                MOTION_SECONDS_MIN, min(MOTION_SECONDS_MAX, motion_seconds)
            )
            shortcuts = self._build_shortcuts(user_input)
            names_lower = [shortcut["name"].casefold() for shortcut in shortcuts]
            if len(names_lower) != len(set(names_lower)):
                return self.async_show_form(
                    step_id="init",
                    data_schema=self._schema(
                        current_name,
                        current_linked,
                        current_motion,
                        current_shortcuts,
                        choices,
                    ),
                    errors={"base": "duplicate_shortcut_names"},
                    description_placeholders={"address": address},
                )

            await store.async_save(shortcuts)

            new_data = {
                **entry.data,
                CONF_NAME: name,
                CONF_MOTION_SECONDS: motion_seconds,
            }
            new_data.pop(CONF_SHORTCUTS, None)
            if linked:
                new_data[CONF_LINKED_ADDRESS] = linked
            else:
                new_data.pop(CONF_LINKED_ADDRESS, None)

            options: dict[str, Any] = {
                CONF_NAME: name,
                CONF_MOTION_SECONDS: motion_seconds,
            }
            if linked:
                options[CONF_LINKED_ADDRESS] = linked

            # Persist linked MAC in both data and options so discovery
            # exclusion works even before/without options reload quirks.
            # Shortcuts live in the shared domain store, not per entry.
            self.hass.config_entries.async_update_entry(
                entry,
                title=name,
                data=new_data,
                options=options,
            )

            # Reload sibling chairs so shared shortcut buttons stay in sync.
            for other in self.hass.config_entries.async_entries(DOMAIN):
                if other.entry_id == entry.entry_id:
                    continue
                self.hass.async_create_task(
                    self.hass.config_entries.async_reload(other.entry_id)
                )

            return self.async_create_entry(title="", data=options)

        return self.async_show_form(
            step_id="init",
            data_schema=self._schema(
                current_name,
                current_linked,
                current_motion,
                current_shortcuts,
                choices,
            ),
            description_placeholders={"address": address},
        )

    @staticmethod
    def _schema(
        current_name: str,
        current_linked: str,
        current_motion: int,
        current_shortcuts: list[ChairShortcut],
        choices: dict[str, str],
    ) -> vol.Schema:
        shortcuts_by_slot = {shortcut.slot: shortcut for shortcut in current_shortcuts}
        default_linked = current_linked if current_linked in choices else LINKED_NONE
        schema: dict[Any, Any] = {
            vol.Required(CONF_NAME, default=current_name): str,
            vol.Required(CONF_LINKED_ADDRESS, default=default_linked): vol.In(choices),
            vol.Optional("linked_address_manual"): str,
            vol.Required(CONF_MOTION_SECONDS, default=current_motion): vol.All(
                vol.Coerce(int),
                vol.Range(min=MOTION_SECONDS_MIN, max=MOTION_SECONDS_MAX),
            ),
        }
        for slot in range(1, SHORTCUTS_MAX + 1):
            current = shortcuts_by_slot.get(slot)
            schema[
                vol.Optional(
                    f"shortcut_{slot}_name", default=current.name if current else ""
                )
            ] = str
            schema[
                vol.Required(
                    f"shortcut_{slot}_action",
                    default=current.action if current else "all_open",
                )
            ] = vol.In(SHORTCUT_ACTION_LABELS)
            schema[
                vol.Required(
                    f"shortcut_{slot}_duration",
                    default=(
                        current.duration if current else SHORTCUT_DURATION_DEFAULT
                    ),
                )
            ] = vol.All(
                vol.Coerce(int),
                vol.Range(min=SHORTCUT_DURATION_MIN, max=SHORTCUT_DURATION_MAX),
            )
        return vol.Schema(schema)

    @staticmethod
    def _build_shortcuts(user_input: dict[str, Any]) -> list[dict[str, Any]]:
        shortcuts: list[dict[str, Any]] = []
        for slot in range(1, SHORTCUTS_MAX + 1):
            name = str(user_input.get(f"shortcut_{slot}_name", "")).strip()
            if not name:
                continue
            action = str(user_input.get(f"shortcut_{slot}_action", "all_open"))
            try:
                duration = int(
                    user_input.get(
                        f"shortcut_{slot}_duration", SHORTCUT_DURATION_DEFAULT
                    )
                )
            except (TypeError, ValueError):
                duration = SHORTCUT_DURATION_DEFAULT
            duration = max(SHORTCUT_DURATION_MIN, min(SHORTCUT_DURATION_MAX, duration))
            shortcuts.append({"name": name, "action": action, "duration": duration})
        return shortcuts
