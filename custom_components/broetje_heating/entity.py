"""Base entity for the Brötje Heatpump integration."""

from __future__ import annotations

from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, SUB_DEVICE_LABELS
from .coordinator import BroetjeModbusCoordinator
from .zone_display import zone_label


class BroetjeEntity(CoordinatorEntity[BroetjeModbusCoordinator]):
    """Base class for Brötje Heatpump entities."""

    _attr_has_entity_name = True
    _register_key: str | None = None

    def __init__(
        self,
        coordinator: BroetjeModbusCoordinator,
        entity_key: str,
        zone_number: int | None = None,
        sub_device: str | None = None,
    ) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self._entity_key = entity_key
        self._zone_number = zone_number
        self._sub_device = sub_device

        # Generate unique ID based on device and entity key
        device_id = (
            coordinator.config_entry.unique_id or coordinator.config_entry.entry_id
        )
        self._attr_unique_id = f"{device_id}_{entity_key}"

        # Apply entity classification (category + enabled_default)
        category, enabled = coordinator.entity_classification.get(
            entity_key, (None, True)
        )
        if category == "diagnostic":
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        self._attr_entity_registry_enabled_default = enabled

    @property
    def device_info(self) -> DeviceInfo:
        """Return device information, routing zone entities to sub-devices."""
        entry_id = self.coordinator.config_entry.entry_id

        if self._zone_number is not None:
            zone_type = (self.coordinator.data or {}).get(
                f"zone{self._zone_number}_zone_type"
            )
            function = (self.coordinator.data or {}).get(
                f"zone{self._zone_number}_function"
            )
            label = zone_label(
                self._zone_number, int(zone_type) if zone_type is not None else -1,
                int(function) if function is not None else -1,
                german=self.coordinator.hass.config.language.startswith("de"),
                alias=self.coordinator.config_entry.data.get("zone_names", {}).get(
                    str(self._zone_number)
                ),
            )
            return DeviceInfo(
                identifiers={(DOMAIN, f"{entry_id}_zone_{self._zone_number}")},
                name=f"Brötje {label}",
                manufacturer=self.coordinator.device_manufacturer,
                model=self.coordinator.device_model,
                via_device=(DOMAIN, entry_id),
            )

        if self._sub_device is not None:
            label = SUB_DEVICE_LABELS.get(
                self._sub_device, self._sub_device.replace("_", " ").title()
            )
            return DeviceInfo(
                identifiers={(DOMAIN, f"{entry_id}_{self._sub_device}")},
                name=f"Brötje {self.coordinator.device_model} – {label}",
                manufacturer=self.coordinator.device_manufacturer,
                model=self.coordinator.device_model,
                via_device=(DOMAIN, entry_id),
            )

        return DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name=f"Brötje {self.coordinator.device_model}",
            manufacturer=self.coordinator.device_manufacturer,
            model=self.coordinator.device_model,
            serial_number=self.coordinator.device_serial,
            sw_version=self.coordinator.device_firmware,
        )

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return register metadata as extra state attributes."""
        if self._register_key is None:
            return None

        reg_config = self.coordinator.register_map.get(self._register_key)
        if reg_config is None:
            return None

        attrs: dict[str, Any] = {
            "register_address": reg_config["address"],
            "register_type": reg_config.get("type", "holding"),
            "register_size": reg_config.get("count", 1),
            "data_type": reg_config.get("data_type", "int16"),
        }

        entity_config = (
            self.coordinator.sensors.get(self._entity_key)
            or self.coordinator.binary_sensors.get(self._entity_key)
            or self.coordinator.numbers.get(self._entity_key)
            or self.coordinator.selects.get(self._entity_key)
            or {}
        )
        if description := entity_config.get("description_de"):
            attrs["beschreibung"] = description
        if self._register_key == "backup_block_outdoor_temperature" and (
            raw := self.coordinator.raw_register_words.get(self._register_key)
        ) is not None:
            attrs["modbus_rohwert"] = raw
        if self._entity_key in self.coordinator.numbers:
            attrs["hmi_wertebereich"] = entity_config.get("hmi_range", "nicht verifiziert")
            max_value = reg_config.get("max")
            step_value = reg_config.get("step")
            if (max_by_zone_type := reg_config.get("max_by_zone_type")) and (
                self._zone_number is not None
            ):
                zone_type = (self.coordinator.data or {}).get(
                    f"zone{self._zone_number}_zone_type"
                )
                if zone_type is not None:
                    max_value = max_by_zone_type.get(int(zone_type), max_value)
                    step_value = reg_config.get("step_by_zone_type", {}).get(
                        int(zone_type), step_value
                    )
            attrs["ha_schutzbereich"] = (
                f"{reg_config['min']}–{max_value} "
                f"(Schritt {step_value}; HA-Begrenzung)"
            ) if all(key in reg_config for key in ("min", "max", "step")) else "nicht festgelegt"
        elif self._entity_key in self.coordinator.sensors and reg_config.get("writable"):
            attrs["hmi_wertebereich"] = "nicht verifiziert; nur lesend in HA"
        if criticality := entity_config.get("criticality"):
            is_control = (
                self._entity_key in self.coordinator.numbers
                or self._entity_key in self.coordinator.selects
            )
            attrs["parameterklasse"] = (
                ("sicherheitskritisch" if criticality == "safety" else "regelungsrelevant")
                + (" – Bedienelement" if is_control else " – nur lesen")
            )

        scale = reg_config.get("scale", 1)
        if scale != 1:
            attrs["scaling_factor"] = scale

        if bit := reg_config.get("bit"):
            attrs["bit_position"] = bit

        return attrs
