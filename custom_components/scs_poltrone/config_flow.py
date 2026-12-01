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
    DOMAIN,
    LOCAL_NAME_STARTSWITH,
    SERVICE_UUID,
)
from .device import entry_address, entry_linked_address, entry_name, used_addresses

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
            found[format_mac(info.address)] = info
    return found


class SCSPoltroneConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for SCS Poltrone.

    Each chair is its own config entry (unique_id = primary MAC). An optional
    linked accessory MAC (RGB / extras) is attached later via options and
    stays on the same HA device.
    """

    VERSION = 1

    def __init__(self) -> None:
        self._discovery: BluetoothServiceInfoBleak | None = None
        self._discovered: dict[str, BluetoothServiceInfoBleak] = {}
        self._address: str | None = None
        self._default_name: str | None = None

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow for name + linked accessory MAC."""
        return SCSPoltroneOptionsFlow()

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> ConfigFlowResult:
        """Handle Bluetooth discovery."""
        if not _matches(discovery_info):
            return self.async_abort(reason="not_supported")

        address = format_mac(discovery_info.address)
        claimed = used_addresses(self._async_current_entries())
        if address in claimed:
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
        claimed = used_addresses(self._async_current_entries())

        for address, info in _discovered_map(self.hass).items():
            if address in claimed:
                continue
            self._discovered[address] = info

        if user_input is not None:
            address = format_mac(user_input[CONF_ADDRESS])
            await self.async_set_unique_id(address, raise_on_progress=False)
            self._abort_if_unique_id_configured()
            self._address = address
            if address in self._discovered:
                info = self._discovered[address]
                self._default_name = info.name or address
            else:
                self._default_name = address
            return await self.async_step_name()

        if not self._discovered:
            return await self.async_step_manual()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_ADDRESS): vol.In(
                        {
                            addr: f"{info.name or 'ECBLE'} ({addr})"
                            for addr, info in self._discovered.items()
                        }
                    )
                }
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
            address = format_mac(user_input[CONF_ADDRESS])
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
    """Rename a chair and link an accessory MAC for RGB / extras."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage options for an existing chair."""
        entry = self.config_entry
        address = entry_address(entry)
        current_name = entry_name(entry)
        current_linked = entry_linked_address(entry) or LINKED_NONE

        claimed = used_addresses(
            self.hass.config_entries.async_entries(DOMAIN),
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
                linked = format_mac(str(linked_raw))
                if linked == address:
                    linked = None
                elif linked in claimed:
                    return self.async_show_form(
                        step_id="init",
                        data_schema=self._schema(
                            current_name, current_linked, choices
                        ),
                        errors={CONF_LINKED_ADDRESS: "address_in_use"},
                        description_placeholders={"address": address},
                    )

            new_data = {**entry.data, CONF_NAME: name}
            if linked:
                new_data[CONF_LINKED_ADDRESS] = linked
            else:
                new_data.pop(CONF_LINKED_ADDRESS, None)

            options = {CONF_NAME: name}
            if linked:
                options[CONF_LINKED_ADDRESS] = linked

            self.hass.config_entries.async_update_entry(
                entry,
                title=name,
                data=new_data,
            )
            return self.async_create_entry(title="", data=options)

        return self.async_show_form(
            step_id="init",
            data_schema=self._schema(current_name, current_linked, choices),
            description_placeholders={"address": address},
        )

    @staticmethod
    def _schema(
        current_name: str,
        current_linked: str,
        choices: dict[str, str],
    ) -> vol.Schema:
        default_linked = current_linked if current_linked in choices else LINKED_NONE
        return vol.Schema(
            {
                vol.Required(CONF_NAME, default=current_name): str,
                vol.Required(CONF_LINKED_ADDRESS, default=default_linked): vol.In(
                    choices
                ),
                vol.Optional("linked_address_manual"): str,
            }
        )
