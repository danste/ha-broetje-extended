"""Config flow for Brötje Heatpump integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .const import (
    CONF_DEBUG_REGISTER_ACCESS,
    CONF_SCAN_INTERVAL,
    CONF_UNIT_ID,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_UNIT_ID,
    DOMAIN,
)
from .devices import CONF_DEVICE_TYPE, DEVICE_MODELS, DeviceType
from .devices.iwr import ZONE_ADDR_OFFSET, ZONE_FUNCTION_BASE_ADDR, ZONE_TYPE_BASE_ADDR
from .zone_display import zone_is_active, zone_label

_LOGGER = logging.getLogger(__name__)

STEP_CONNECTION_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): str,
        vol.Required(CONF_PORT, default=DEFAULT_PORT): int,
        vol.Required(CONF_UNIT_ID, default=DEFAULT_UNIT_ID): int,
    }
)

_ZONE_TYPE_LABELS: dict[int, str] = {
    0: "not present",
    1: "CH only",
    2: "CH + cooling",
    3: "DHW",
    4: "process heat",
    5: "swimming pool",
    254: "other",
    255: "undefined",
}


class CannotConnect(Exception):
    """Error to indicate we cannot connect."""


async def detect_zones(
    client: Any, unit_id: int, *, german: bool = False
) -> list[dict[str, Any]]:
    """Read zone_type and zone_function registers for all 12 zones.

    Returns list of 12 dicts with keys: zone, zone_type, zone_function, active, label.
    """
    results: list[dict[str, Any]] = []
    for z in range(12):
        zn = z + 1
        type_addr = ZONE_TYPE_BASE_ADDR + ZONE_ADDR_OFFSET * z
        func_addr = ZONE_FUNCTION_BASE_ADDR + ZONE_ADDR_OFFSET * z

        zone_type: int | None = None
        zone_function: int | None = None

        try:
            type_result = await client.read_holding_registers(
                address=type_addr, count=1, device_id=unit_id
            )
            if type_result.isError():
                _LOGGER.warning(
                    "Zone %d: zone_type read error at addr %d: %s",
                    zn,
                    type_addr,
                    type_result,
                )
            else:
                zone_type = type_result.registers[0]

            func_result = await client.read_holding_registers(
                address=func_addr, count=1, device_id=unit_id
            )
            if func_result.isError():
                _LOGGER.warning(
                    "Zone %d: zone_function read error at addr %d: %s",
                    zn,
                    func_addr,
                    func_result,
                )
            else:
                zone_function = func_result.registers[0]
        except Exception:
            _LOGGER.exception("Zone %d: exception reading registers", zn)

        active = zone_is_active(zone_type, zone_function)
        if active:
            label = zone_label(zn, zone_type, zone_function or -1, german=german)
        elif zone_type is None:
            label = f"Zone {zn} – {'Lesefehler' if german else 'read error'}"
        else:
            label = f"Zone {zn} – {_ZONE_TYPE_LABELS.get(zone_type, f'type {zone_type}')}"

        results.append(
            {
                "zone": zn,
                "zone_type": zone_type,
                "zone_function": zone_function,
                "active": active,
                "label": label,
            }
        )

    return results


def _build_zone_select_schema(
    zone_options: list[SelectOptionDict],
    preselected: list[str],
) -> vol.Schema:
    """Build a voluptuous schema with a multi-select zone selector."""
    return vol.Schema(
        {
            vol.Required("zones", default=preselected): SelectSelector(
                SelectSelectorConfig(
                    options=zone_options,
                    multiple=True,
                    mode=SelectSelectorMode.LIST,
                )
            )
        }
    )


def _parse_zone_selection(user_input: dict[str, Any]) -> list[int]:
    """Parse zone selection from form input, returning sorted 1-based zone numbers."""
    return sorted(int(z) for z in user_input["zones"])


def _zone_name_schema(zones: list[int], names: dict[str, str]) -> vol.Schema:
    """Offer an optional installation-local name for each selected zone."""
    return vol.Schema({
        vol.Optional(f"zone_{zone}_name", default=names.get(str(zone), "")): vol.All(
            str, vol.Length(max=40)
        )
        for zone in zones
    })


def _parse_zone_names(user_input: dict[str, Any], zones: list[int]) -> dict[str, str]:
    """Store only nonempty names of configured zones."""
    return {
        str(zone): name
        for zone in zones
        if (name := user_input.get(f"zone_{zone}_name", "").strip())
    }


# ---------------------------------------------------------------------------
# Options flow
# ---------------------------------------------------------------------------


class BroetjeOptionsFlow(OptionsFlow):
    """Handle options for Brötje Heatpump."""

    def __init__(self) -> None:
        """Initialize options flow."""
        self._zone_options: list[SelectOptionDict] = []
        self._preselected: list[str] = []

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Entry point: show menu for IWR, or go straight to general for ISR."""
        device_type = self.config_entry.data.get(CONF_DEVICE_TYPE)
        if device_type == DeviceType.IWR.value:
            return self.async_show_menu(
                step_id="init",
                menu_options=["general", "zone_config", "zone_names"],
            )
        return await self.async_step_general(user_input)

    async def async_step_general(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage scan interval options."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)

        current_interval = self.config_entry.options.get(
            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
        )
        current_debug_access = self.config_entry.options.get(
            CONF_DEBUG_REGISTER_ACCESS, False
        )

        return self.async_show_form(
            step_id="general",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_SCAN_INTERVAL, default=current_interval): vol.All(
                        int, vol.Range(min=10, max=3600)
                    ),
                    vol.Required(
                        CONF_DEBUG_REGISTER_ACCESS, default=current_debug_access
                    ): bool,
                }
            ),
        )

    async def async_step_zone_config(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Zone configuration sub-menu: autodetect or manual."""
        return self.async_show_menu(
            step_id="zone_config",
            menu_options=["zones_auto", "zones_manual"],
        )

    async def async_step_zones_auto(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Autodetect zones via the running coordinator."""
        if user_input is not None:
            if not _parse_zone_selection(user_input):
                return self.async_show_form(
                    step_id="zones_auto",
                    data_schema=_build_zone_select_schema(
                        self._zone_options, self._preselected
                    ),
                    errors={"base": "no_zones_selected"},
                )
            return await self._async_save_zones(user_input)

        coordinator = self.config_entry.runtime_data
        if coordinator._client is None or not coordinator._client.connected:
            return self.async_show_form(
                step_id="zones_auto",
                data_schema=_build_zone_select_schema([], []),
                errors={"base": "cannot_connect"},
            )
        zone_info = await detect_zones(
            coordinator._client, coordinator._unit_id,
            german=self.hass.config.language.startswith("de"),
        )
        zone_info = [z for z in zone_info if z["active"]]

        self._zone_options = [
            SelectOptionDict(value=str(z["zone"]), label=z["label"]) for z in zone_info
        ]
        self._preselected = [str(z["zone"]) for z in zone_info if z["active"]]

        return self.async_show_form(
            step_id="zones_auto",
            data_schema=_build_zone_select_schema(
                self._zone_options, self._preselected
            ),
            errors={"base": "no_zones_detected"} if not zone_info else {},
        )

    async def async_step_zones_manual(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manually select zones with current zones pre-checked."""
        if user_input is not None:
            return await self._async_save_zones(user_input)

        current_zones = self.config_entry.data.get("zones", [1])
        self._zone_options = [
            SelectOptionDict(value=str(z), label=f"Zone {z}") for z in range(1, 13)
        ]
        self._preselected = [str(z) for z in current_zones]

        return self.async_show_form(
            step_id="zones_manual",
            data_schema=_build_zone_select_schema(
                self._zone_options, self._preselected
            ),
        )

    async def _async_save_zones(self, user_input: dict[str, Any]) -> ConfigFlowResult:
        """Save the selected zones to entry.data and trigger reload."""
        zones = _parse_zone_selection(user_input)
        new_data = {**self.config_entry.data, "zones": zones}
        self.hass.config_entries.async_update_entry(self.config_entry, data=new_data)
        self.hass.async_create_task(
            self.hass.config_entries.async_reload(self.config_entry.entry_id)
        )
        return self.async_create_entry(data=self.config_entry.options)

    async def async_step_zone_names(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Rename configured zones without hard-coding the owner's floor plan."""
        zones = self.config_entry.data.get("zones", [1])
        if user_input is not None:
            names = _parse_zone_names(user_input, zones)
            self.hass.config_entries.async_update_entry(
                self.config_entry,
                data={**self.config_entry.data, "zone_names": names},
            )
            self.hass.async_create_task(
                self.hass.config_entries.async_reload(self.config_entry.entry_id)
            )
            return self.async_create_entry(data=self.config_entry.options)
        return self.async_show_form(
            step_id="zone_names",
            data_schema=_zone_name_schema(
                zones, self.config_entry.data.get("zone_names", {})
            ),
        )


# ---------------------------------------------------------------------------
# Config flow
# ---------------------------------------------------------------------------


class BroetjeHeatpumpConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Brötje Heatpump."""

    VERSION = 3
    MINOR_VERSION = 1

    @staticmethod
    def async_get_options_flow(
        config_entry: ConfigEntry,
    ) -> BroetjeOptionsFlow:
        """Get the options flow handler."""
        return BroetjeOptionsFlow()

    def __init__(self) -> None:
        """Initialize the flow."""
        self._device_type: DeviceType | None = None
        self._connection_data: dict[str, Any] = {}
        self._zone_options: list[SelectOptionDict] = []
        self._preselected: list[str] = []

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle device type selection via menu."""
        return self.async_show_menu(
            step_id="user",
            menu_options=["isr", "iwr"],
        )

    async def async_step_isr(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle ISR connection setup."""
        self._device_type = DeviceType.ISR
        return await self._async_step_connection(user_input)

    async def async_step_iwr(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle IWR connection setup."""
        self._device_type = DeviceType.IWR
        return await self._async_step_connection(user_input)

    async def _async_step_connection(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle connection details (shared by ISR and IWR steps)."""
        errors: dict[str, str] = {}

        if user_input is not None:
            try:
                await self._test_connection(
                    user_input[CONF_HOST],
                    user_input[CONF_PORT],
                    user_input[CONF_UNIT_ID],
                )
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected exception")
                errors["base"] = "unknown"
            else:
                if self._device_type == DeviceType.IWR:
                    self._connection_data = user_input
                    return await self.async_step_iwr_zone_method()

                return await self._async_create_entry(user_input)

        return self.async_show_form(
            step_id=self._device_type.value,
            data_schema=STEP_CONNECTION_DATA_SCHEMA,
            errors=errors,
        )

    async def async_step_iwr_zone_method(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Zone configuration method menu: autodetect or manual."""
        return self.async_show_menu(
            step_id="iwr_zone_method",
            menu_options=["iwr_zones_auto", "iwr_zones_manual"],
        )

    async def async_step_iwr_zones_auto(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Autodetect zones and present multi-select with pre-checked active zones."""
        if user_input is not None:
            zones = _parse_zone_selection(user_input)
            if not zones:
                return self.async_show_form(
                    step_id="iwr_zones_auto",
                    data_schema=_build_zone_select_schema(
                        self._zone_options, self._preselected
                    ),
                    errors={"base": "no_zones_selected"},
                )
            self._connection_data["zones"] = zones
            return await self.async_step_iwr_zone_names()

        from pymodbus.client import AsyncModbusTcpClient

        client = AsyncModbusTcpClient(
            host=self._connection_data[CONF_HOST],
            port=self._connection_data[CONF_PORT],
        )
        try:
            connected = await client.connect()
            if not connected:
                _LOGGER.error("Zone detection: failed to connect to Modbus device")
                zone_info = []
            else:
                zone_info = await detect_zones(
                    client, self._connection_data[CONF_UNIT_ID],
                    german=self.hass.config.language.startswith("de"),
                )
            zone_info = [z for z in zone_info if z["active"]]
        finally:
            client.close()

        self._zone_options = [
            SelectOptionDict(value=str(z["zone"]), label=z["label"]) for z in zone_info
        ]
        self._preselected = [str(z["zone"]) for z in zone_info if z["active"]]

        return self.async_show_form(
            step_id="iwr_zones_auto",
            data_schema=_build_zone_select_schema(
                self._zone_options, self._preselected
            ),
            errors={"base": "cannot_connect" if not connected else "no_zones_detected"}
            if not zone_info else {},
        )

    async def async_step_iwr_zones_manual(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manually select zones from all 12 options."""
        if user_input is not None:
            self._connection_data["zones"] = _parse_zone_selection(user_input)
            return await self.async_step_iwr_zone_names()

        self._zone_options = [
            SelectOptionDict(value=str(z), label=f"Zone {z}") for z in range(1, 13)
        ]

        return self.async_show_form(
            step_id="iwr_zones_manual",
            data_schema=_build_zone_select_schema(self._zone_options, []),
        )

    async def async_step_iwr_zone_names(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Allow meaningful local zone names during initial setup."""
        zones = self._connection_data["zones"]
        if user_input is not None:
            self._connection_data["zone_names"] = _parse_zone_names(user_input, zones)
            return await self._async_create_entry(self._connection_data)
        return self.async_show_form(
            step_id="iwr_zone_names",
            data_schema=_zone_name_schema(zones, {}),
        )

    async def _async_create_entry(
        self, connection_data: dict[str, Any]
    ) -> ConfigFlowResult:
        """Create a config entry from validated connection data."""
        device_type = self._device_type.value
        unique_id = f"broetje_{device_type}_{connection_data[CONF_HOST]}_{connection_data[CONF_UNIT_ID]}"
        await self.async_set_unique_id(unique_id)
        self._abort_if_unique_id_configured()

        model_name = DEVICE_MODELS[self._device_type]
        data = {**connection_data, CONF_DEVICE_TYPE: device_type}

        return self.async_create_entry(
            title=f"Brötje {model_name} ({connection_data[CONF_HOST]})",
            data=data,
        )

    async def _test_connection(self, host: str, port: int, unit_id: int) -> None:
        """Test if we can connect to the Modbus device."""
        from pymodbus.client import AsyncModbusTcpClient

        client = AsyncModbusTcpClient(host=host, port=port)

        try:
            _LOGGER.debug("Attempting to connect to %s:%s", host, port)

            connected = await client.connect()
            if not connected:
                _LOGGER.error("Failed to connect to %s:%s", host, port)
                raise CannotConnect(f"Failed to connect to {host}:{port}")

            _LOGGER.info("Connection test successful for %s:%s", host, port)

        except OSError as err:
            _LOGGER.error("OS error during connection test: %s", err)
            raise CannotConnect(str(err)) from err
        finally:
            client.close()
