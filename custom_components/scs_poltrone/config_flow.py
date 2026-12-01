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
from homeassistant.core import callback
from homeassistant.helpers.device_registry import format_mac

from .const import DOMAIN, LOCAL_NAME_STARTSWITH, SERVICE_UUID
from .entity import async_device_name


def _matches(info: BluetoothServiceInfoBleak) -> bool:
    name = (info.name or "").upper()
    if name.startswith(LOCAL_NAME_STARTSWITH):
        return True
    service_uuids = {u.lower() for u in (info.service_uuids or [])}
    return SERVICE_UUID in service_uuids


class SCSPoltroneConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for SCS Poltrone.

    Each chair is its own config entry (unique_id = MAC). Add the
    integration once per chair and give each a friendly name so you can
    target them separately in the UI and automations.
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
        """Return the options flow for renaming a chair."""
        return SCSPoltroneOptionsFlow()

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> ConfigFlowResult:
        """Handle Bluetooth discovery."""
        if not _matches(discovery_info):
            return self.async_abort(reason="not_supported")

        await self.async_set_unique_id(format_mac(discovery_info.address))
        self._abort_if_unique_id_configured()
        self._discovery = discovery_info
        self._address = format_mac(discovery_info.address)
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

        current = {
            format_mac(entry.unique_id)
            for entry in self._async_current_entries()
            if entry.unique_id
        }

        for info in async_discovered_service_info(self.hass, connectable=True):
            address = format_mac(info.address)
            if address in current or not _matches(info):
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
    """Rename a configured chair without re-adding it."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage options for an existing chair."""
        entry = self.config_entry
        address = format_mac(entry.data[CONF_ADDRESS])
        current_name = async_device_name(entry)

        if user_input is not None:
            name = (user_input.get(CONF_NAME) or "").strip() or address
            self.hass.config_entries.async_update_entry(
                entry,
                title=name,
                data={**entry.data, CONF_NAME: name},
            )
            return self.async_create_entry(title="", data={CONF_NAME: name})

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_NAME, default=current_name): str,
                }
            ),
            description_placeholders={"address": address},
        )
