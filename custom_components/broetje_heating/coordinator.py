"""DataUpdateCoordinator for the Brötje Heatpump integration."""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import timedelta
from typing import Any, ClassVar

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from pymodbus.client import AsyncModbusTcpClient
from pymodbus.exceptions import ModbusException

from .const import (
    ALWAYS_PRESENT_SUBDEVICES,
    CONF_SCAN_INTERVAL,
    CONF_UNIT_ID,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_UNIT_ID,
    DOMAIN,
    MANUFACTURER,
    READ_ONLY_BUILD,
    REG_HOLDING,
    REG_INPUT,
    SUBDEV_BUFFER_TANK,
    SUBDEV_HYBRID,
    SUBDEV_SOLAR,
)
from .devices import CONF_DEVICE_TYPE, DEVICE_MODELS, DeviceType, get_device_config
from .iwr_time_formats import decode_cia_time_of_day, decode_day_schedule
from .iwr_write_policy import (
    is_permitted_control,
    permitted_zone_types,
    validate_value,
    validate_zone_value,
    zone_number,
)
from .zone_display import (
    is_video_zone_parameter,
    should_expose_iwr_entity,
    zone_is_active,
)

_LOGGER = logging.getLogger(__name__)


class BroetjeModbusCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator for fetching data from Brötje Heatpump via Modbus."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize the coordinator."""
        scan_interval = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(seconds=scan_interval),
        )
        self._host = entry.data[CONF_HOST]
        self._port = entry.data[CONF_PORT]
        self._unit_id = entry.data.get(CONF_UNIT_ID, DEFAULT_UNIT_ID)
        self._client: AsyncModbusTcpClient | None = None
        self._lock = asyncio.Lock()
        self._write_lock = asyncio.Lock()
        self._last_write_at = 0.0

        # Load device-specific configuration
        device_type_str = entry.data.get(CONF_DEVICE_TYPE, DeviceType.ISR.value)
        self._device_type = DeviceType(device_type_str)
        zones = entry.data.get("zones", [1])
        device_config = get_device_config(self._device_type, zones=zones)
        self.register_map: dict[str, Any] = device_config["register_map"]
        self.sensors: dict[str, Any] = device_config["sensors"]
        self.binary_sensors: dict[str, Any] = device_config["binary_sensors"]
        self.numbers: dict[str, Any] = device_config.get("numbers", {})
        self.selects: dict[str, Any] = device_config.get("selects", {})
        self.climates: dict[str, Any] = device_config.get("climates", {})
        self.enum_maps: dict[str, dict[int, str]] = device_config["enum_maps"]
        self.entity_classification: dict[str, tuple[str | None, bool]] = (
            device_config.get("entity_classification", {})
        )

        # Device info
        self.device_serial: str | None = None
        self.device_model: str = DEVICE_MODELS.get(self._device_type, "Heatpump")
        self.device_manufacturer: str = MANUFACTURER
        self.device_firmware: str | None = None

        # Sub-devices active for this installation; populated during _async_setup
        self.active_sub_devices: set[str] = set()
        self.startup_hidden_entities: set[str] = set()
        # Preserve the unscaled HP000 register word for display comparison.
        self.raw_register_words: dict[str, int] = {}

    def simplify_iwr_entities(self) -> None:
        """Keep only relevant, readable entities in a fresh IWR setup.

        A missing first-poll value is not proof of absent hardware. This only
        changes the HA presentation for this setup, never the register map or
        the physical system. A later reload can rediscover recovered values.
        """
        if self._device_type != DeviceType.IWR or self.data is None:
            return
        for platform in (self.sensors, self.binary_sensors, self.numbers, self.selects):
            for key, config in list(platform.items()):
                zone = config.get("zone_number")
                zone_type = self.data.get(f"zone{zone}_zone_type") if zone else None
                function = self.data.get(f"zone{zone}_function") if zone else None
                if zone and not zone_is_active(zone_type, function):
                    zone_type = None
                enum_name = config.get("enum_map")
                raw_value = self.data.get(config["register"])
                enum_valid = enum_name is None or (
                    raw_value is not None
                    and int(raw_value) in self.enum_maps.get(enum_name, {})
                )
                enabled_by_default = self.entity_classification.get(
                    key, (None, True)
                )[1]
                if not should_expose_iwr_entity(
                    key, zone_type, raw_value, enabled_by_default,
                    enum_valid=enum_valid,
                ) or (
                    (platform is self.numbers or platform is self.selects)
                    and not self.is_control_available(config["register"])
                ):
                    del platform[key]
                    self.startup_hidden_entities.add(key)
                elif is_video_zone_parameter(key):
                    category = self.entity_classification.get(key, (None, True))[0]
                    self.entity_classification[key] = (category, True)
        for key, config in list(self.climates.items()):
            zone = config.get("zone_number")
            zone_type = self.data.get(f"zone{zone}_zone_type") if zone else None
            function = self.data.get(f"zone{zone}_function") if zone else None
            if not zone_is_active(zone_type, function) or zone_type not in (1, 2) or any(
                self.data.get(config[field]) is None
                for field in ("setpoint_register", "control_mode_register")
            ):
                del self.climates[key]
                self.startup_hidden_entities.add(key)
        _LOGGER.info(
            "Simplified IWR presentation: omitted %d unavailable or inapplicable entities",
            len(self.startup_hidden_entities),
        )

    def update_scan_interval(self, scan_interval: int) -> None:
        """Update the polling interval (called when options change)."""
        self.update_interval = timedelta(seconds=scan_interval)
        _LOGGER.info("Scan interval updated to %d seconds", scan_interval)

    async def _async_setup(self) -> None:
        """Set up the coordinator (called during first refresh)."""
        await self._connect()
        await self._read_device_info()
        await self._detect_sub_devices()

    async def _connect(self) -> None:
        """Establish connection to the Modbus device."""
        if self._client is not None and self._client.connected:
            return

        self._client = AsyncModbusTcpClient(
            host=self._host,
            port=self._port,
        )

        if not await self._client.connect():
            raise UpdateFailed(f"Failed to connect to {self._host}:{self._port}")

        _LOGGER.debug("Connected to Modbus device at %s:%s", self._host, self._port)

    async def _disconnect(self) -> None:
        """Disconnect from the Modbus device."""
        if self._client is not None:
            self._client.close()
            self._client = None
            _LOGGER.debug("Disconnected from Modbus device")

    async def _read_device_info(self) -> None:
        """Read device identification information."""
        # TODO: Implement reading device info from Modbus registers
        # This will be populated once we have the register addresses from the PDF

    # Sentinel values that indicate a register/subsystem is not present.
    # 0xFF   (255)   — UINT8 / ENUM8 "no data" sentinel
    # 0xFFFF (65535) — UINT16 "no data" sentinel (also returned by some devices
    #                  for registers that exist in the spec but are not wired up)
    _DETECTION_SENTINELS: frozenset[int] = frozenset({0xFF, 0xFFFF})

    async def _detect_sub_devices(self) -> None:
        """Detect which optional sub-devices are present on this installation.

        Always-present sub-devices (boiler, service) are added unconditionally
        for IWR devices. Conditional sub-devices are detected by probing a
        characteristic register: a non-sentinel, non-zero response means the
        subsystem is present.
        """
        if self._device_type != DeviceType.IWR:
            return

        # Always-present sub-devices for IWR
        self.active_sub_devices = set(ALWAYS_PRESENT_SUBDEVICES)

        # Buffer Tank: reg 197 (UINT8) — value 1 means active; 0 means not active
        result = await self._read_registers(197, 1, REG_HOLDING)
        if result is not None and result[0] == 1:
            self.active_sub_devices.add(SUBDEV_BUFFER_TANK)
            _LOGGER.debug("Sub-device detected: Buffer Tank (reg 197 = %d)", result[0])

        # Solar: reg 8114 (ENUM8 solar boiler status) — present if not a sentinel value
        result = await self._read_registers(8114, 1, REG_HOLDING)
        if result is not None and result[0] not in self._DETECTION_SENTINELS:
            self.active_sub_devices.add(SUBDEV_SOLAR)
            _LOGGER.debug("Sub-device detected: Solar (reg 8114 = 0x%X)", result[0])

        # Hybrid: reg 9204 (UINT8 appliance status) — present if not a sentinel value
        result = await self._read_registers(9204, 1, REG_HOLDING)
        if result is not None and result[0] not in self._DETECTION_SENTINELS:
            self.active_sub_devices.add(SUBDEV_HYBRID)
            _LOGGER.debug("Sub-device detected: Hybrid (reg 9204 = 0x%X)", result[0])

        _LOGGER.info("Active sub-devices: %s", sorted(self.active_sub_devices))

    async def _read_registers(
        self,
        address: int,
        count: int,
        register_type: str,
    ) -> list[int] | None:
        """Read registers from the Modbus device."""
        async with self._lock:
            try:
                await self._connect()

                if register_type == REG_INPUT:
                    result = await self._client.read_input_registers(
                        address=address, count=count, device_id=self._unit_id
                    )
                elif register_type == REG_HOLDING:
                    result = await self._client.read_holding_registers(
                        address=address, count=count, device_id=self._unit_id
                    )
                else:
                    _LOGGER.error("Unknown register type: %s", register_type)
                    return None

                if result.isError():
                    _LOGGER.warning(
                        "Modbus error reading address %s: %s",
                        address,
                        result,
                    )
                    return None

                return list(result.registers)

            except ModbusException as err:
                _LOGGER.error("Modbus exception: %s", err)
                await self._disconnect()
                return None

    def _get_needed_registers(self) -> set[str]:
        """Get the set of register keys needed by enabled entities.

        This checks the entity registry to determine which entities are enabled.
        If an entity is not yet in the registry (first refresh), it's assumed needed.
        Only entities explicitly disabled by the user are skipped.
        """
        entity_registry = er.async_get(self.hass)
        device_id = self.config_entry.unique_id or self.config_entry.entry_id

        needed_registers: set[str] = set()

        # Check sensors
        for sensor_key, sensor_config in self.sensors.items():
            unique_id = f"{device_id}_{sensor_key}"
            entity_id = entity_registry.async_get_entity_id(
                Platform.SENSOR, DOMAIN, unique_id
            )

            # If entity doesn't exist in registry yet, assume we need it
            if entity_id is None:
                # Large, opt-in day schedules must not be polled on first setup.
                if not self.entity_classification.get(sensor_key, (None, True))[1]:
                    continue
                needed_registers.add(sensor_config["register"])
                continue

            entry = entity_registry.async_get(entity_id)
            # If entity exists and is NOT disabled, we need this register
            if entry and not entry.disabled:
                needed_registers.add(sensor_config["register"])

        # Check binary sensors
        for sensor_key, sensor_config in self.binary_sensors.items():
            unique_id = f"{device_id}_{sensor_key}"
            entity_id = entity_registry.async_get_entity_id(
                Platform.BINARY_SENSOR, DOMAIN, unique_id
            )

            # If entity doesn't exist in registry yet, assume we need it
            if entity_id is None:
                needed_registers.add(sensor_config["register"])
                continue

            entry = entity_registry.async_get(entity_id)
            # If entity exists and is NOT disabled, we need this register
            if entry and not entry.disabled:
                needed_registers.add(sensor_config["register"])

        # Check number entities
        for entity_key, entity_config in self.numbers.items():
            unique_id = f"{device_id}_{entity_key}"
            entity_id = entity_registry.async_get_entity_id(
                Platform.NUMBER, DOMAIN, unique_id
            )

            if entity_id is None:
                needed_registers.add(entity_config["register"])
                continue

            entry = entity_registry.async_get(entity_id)
            if entry and not entry.disabled:
                needed_registers.add(entity_config["register"])

        # Check select entities
        for entity_key, entity_config in self.selects.items():
            unique_id = f"{device_id}_{entity_key}"
            entity_id = entity_registry.async_get_entity_id(
                Platform.SELECT, DOMAIN, unique_id
            )

            if entity_id is None:
                needed_registers.add(entity_config["register"])
                continue

            entry = entity_registry.async_get(entity_id)
            if entry and not entry.disabled:
                needed_registers.add(entity_config["register"])

        # Check climate entities — each uses multiple registers
        for entity_key, climate_config in self.climates.items():
            unique_id = f"{device_id}_{entity_key}"
            entity_id = entity_registry.async_get_entity_id(
                Platform.CLIMATE, DOMAIN, unique_id
            )

            climate_registers = {
                climate_config["temperature_register"],
                climate_config["setpoint_register"],
                climate_config["control_mode_register"],
                climate_config["heating_mode_register"],
            }

            if entity_id is None:
                needed_registers.update(climate_registers)
                continue

            entry = entity_registry.async_get(entity_id)
            if entry and not entry.disabled:
                needed_registers.update(climate_registers)

        # A visible control must carry its live zone-type guard in every poll.
        for key in tuple(needed_registers):
            zone = zone_number(key)
            if zone is not None:
                type_key = f"zone{zone}_zone_type"
                if type_key in self.register_map:
                    needed_registers.add(type_key)

        # Always identify configured IWR zones, even when their diagnostic
        # type/function entities are hidden in the simplified presentation.
        if self._device_type == DeviceType.IWR:
            for zone in self.config_entry.data.get("zones", [1]):
                for suffix in ("zone_type", "function"):
                    key = f"zone{zone}_{suffix}"
                    if key in self.register_map:
                        needed_registers.add(key)
            if self.data is None:
                # One startup inventory of display parameters. After pruning,
                # only retained entities are polled normally.
                for key in self.sensors:
                    if is_video_zone_parameter(key):
                        needed_registers.add(self.sensors[key]["register"])

        return needed_registers

    def is_control_available(self, register_key: str) -> bool:
        """Hide a control when its value or required subsystem is unavailable."""
        if self.data is None or self.data.get(register_key) is None:
            return False
        zone = zone_number(register_key)
        if zone is not None:
            zone_type = self.data.get(f"zone{zone}_zone_type")
            return zone_type is not None and int(zone_type) in permitted_zone_types(
                register_key
            )
        return register_key in {
            "backup_block_outdoor_temperature",
            "dhw_minimum_heating_time",
            "dhw_maximum_production_time",
            "backup_stage_start_delay",
            "ch_enabled",
            "dhw_enabled",
            "force_summer_mode",
            "quiet_mode_level",
            "quiet_start_time",
            "quiet_end_time",
        } or (
            register_key == "dhw_eco_comfort_mode"
            and SUBDEV_HYBRID in self.active_sub_devices
        )

    def _group_registers_for_batch_read(
        self, register_keys: set[str]
    ) -> list[dict[str, Any]]:
        """Group registers into batches for efficient reading.

        Groups consecutive or near-consecutive registers to minimize
        the number of Modbus read operations. Reading a few unused
        registers between needed ones is much cheaper than making
        separate Modbus requests.
        """
        if not register_keys:
            return []

        # Modbus allows 125 words, but the device may support fewer.
        # The GTW-08 vendor specification documents approximately 40 words
        # per multi-register request. In particular, do not read a whole
        # 70-word weekly schedule as one request.
        MAX_BATCH_SIZE = 40 if self._device_type == DeviceType.IWR else 100
        # Max gap between registers to still batch them together.
        # Must be 0 (truly consecutive only) because the Brötje device has gaps
        # in its register map (e.g., 24594 exists, 24595 doesn't, 24596 exists).
        # Reading non-existent addresses causes batch read failures.
        # Note: With the formula (addr <= end + MAX_GAP + 1), MAX_GAP=0 means
        # only consecutive addresses (gap of 1) are batched.
        MAX_GAP = 0

        # Build list of register info and sort by type, then address
        registers: list[dict[str, Any]] = []
        for key in register_keys:
            config = self.register_map[key]
            registers.append(
                {
                    "key": key,
                    "address": config["address"],
                    "count": config.get("count", 1),
                    "type": config["type"],
                    "config": config,
                }
            )

        # Sort by register type first (to group holding/input), then by address
        registers.sort(key=lambda x: (x["type"], x["address"]))

        # Group into batches
        batches: list[dict[str, Any]] = []
        current_batch: dict[str, Any] | None = None

        for reg in registers:
            reg_end = reg["address"] + reg["count"] - 1

            if current_batch is None:
                # Start new batch
                current_batch = {
                    "type": reg["type"],
                    "start_address": reg["address"],
                    "end_address": reg_end,
                    "registers": [reg],
                }
            elif (
                reg["type"] == current_batch["type"]
                and reg["address"] <= current_batch["end_address"] + MAX_GAP + 1
                and (reg_end - current_batch["start_address"] + 1) <= MAX_BATCH_SIZE
            ):
                # Add to current batch
                current_batch["registers"].append(reg)
                current_batch["end_address"] = max(
                    current_batch["end_address"], reg_end
                )
            else:
                # Finish current batch and start new one
                batches.append(current_batch)
                current_batch = {
                    "type": reg["type"],
                    "start_address": reg["address"],
                    "end_address": reg_end,
                    "registers": [reg],
                }

        if current_batch:
            batches.append(current_batch)

        return batches

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch data from the Modbus device."""
        data: dict[str, Any] = {}
        self.raw_register_words = {}

        # Get only the registers needed by enabled entities
        needed_registers = self._get_needed_registers()

        if not needed_registers:
            _LOGGER.debug("No enabled entities, skipping Modbus read")
            return data

        # Group registers into batches for efficient reading
        batches = self._group_registers_for_batch_read(needed_registers)

        _LOGGER.debug(
            "Reading %d registers in %d batch(es) for enabled entities",
            len(needed_registers),
            len(batches),
        )

        try:
            async with asyncio.timeout(30):
                for batch in batches:
                    start_addr = batch["start_address"]
                    count = batch["end_address"] - start_addr + 1

                    _LOGGER.debug(
                        "Batch read: type=%s, address=%d, count=%d (%d registers)",
                        batch["type"],
                        start_addr,
                        count,
                        len(batch["registers"]),
                    )

                    result = await self._read_registers(
                        start_addr, count, batch["type"]
                    )

                    if result is not None:
                        # Extract individual register values from batch response
                        for reg in batch["registers"]:
                            offset = reg["address"] - start_addr
                            reg_count = reg["count"]
                            reg_values = result[offset : offset + reg_count]

                            if len(reg_values) == reg_count:
                                if reg["key"] == "backup_block_outdoor_temperature":
                                    self.raw_register_words[reg["key"]] = reg_values[0]
                                data[reg["key"]] = self._process_register_value(
                                    reg_values, reg["config"]
                                )
                            else:
                                _LOGGER.warning(
                                    "Incomplete data for register %s at address %d",
                                    reg["key"],
                                    reg["address"],
                                )
                                data[reg["key"]] = None
                    else:
                        # Batch read failed, mark all registers in batch as None
                        for reg in batch["registers"]:
                            data[reg["key"]] = None

        except TimeoutError as err:
            raise UpdateFailed("Timeout communicating with device") from err
        except ModbusException as err:
            raise UpdateFailed(f"Modbus error: {err}") from err

        return data

    # Standard Modbus sentinel values indicating "not available" / "no data".
    # These are checked against the raw decoded value BEFORE scaling.
    _SENTINEL_VALUES: ClassVar[dict[str, set[int]]] = {
        "int16": {-1, -32768},  # 0xFFFF legacy; 0x8000 vendor invalid
        "uint16": {0xFFFF},  # 65535
        # UINT8 values occupy a full 16-bit register; accept both the 8-bit
        # "no data" sentinel and a 0xFFFF fill from devices that pad it.
        "uint8": {0xFF, 0xFFFF},
        "int32": {-1, -2147483648},  # 0xFFFFFFFF legacy; 0x80000000 vendor invalid
        "uint32": {0xFFFFFFFF},  # 4294967295
    }

    def _process_register_value(
        self,
        registers: list[int],
        config: dict[str, Any],
    ) -> Any:
        """Process raw register values based on configuration."""
        data_type = config.get("data_type", "int16")
        scale = config.get("scale", 1.0)
        bit = config.get("bit")

        if data_type == "cia_time_of_day":
            return decode_cia_time_of_day(registers)
        if data_type == "day_schedule":
            return decode_day_schedule(registers, self.hass.config.language)

        if data_type == "bool":
            value = registers[0]
            if bit is not None:
                return bool(value & (1 << bit))
            return bool(value)

        if data_type == "int16":
            value = registers[0]
            # Convert to signed if necessary
            if value >= 32768:
                value -= 65536
            if value in self._SENTINEL_VALUES.get("int16", ()):
                return None
            return value * scale

        if data_type in ("uint8", "uint16"):
            value = registers[0]
            if value in self._SENTINEL_VALUES.get(data_type, ()):
                return None
            return value * scale

        if data_type == "int32":
            value = (registers[0] << 16) | registers[1]
            if value >= 2147483648:
                value -= 4294967296
            if value in self._SENTINEL_VALUES.get("int32", ()):
                return None
            return value * scale

        if data_type == "uint32":
            value = (registers[0] << 16) | registers[1]
            if value in self._SENTINEL_VALUES.get("uint32", ()):
                return None
            return value * scale

        if data_type == "string":
            # Decode registers as ASCII string
            chars = []
            for reg in registers:
                chars.append(chr((reg >> 8) & 0xFF))
                chars.append(chr(reg & 0xFF))
            return "".join(chars).rstrip("\x00").strip()

        return registers[0] * scale

    @staticmethod
    def _encode_register_value(value: int, data_type: str) -> list[int]:
        """Encode a raw integer value into Modbus register word(s)."""
        if data_type in ("uint8", "uint16"):
            return [value & 0xFFFF]

        if data_type == "int16":
            if value < 0:
                value += 65536
            return [value & 0xFFFF]

        if data_type == "uint32":
            return [(value >> 16) & 0xFFFF, value & 0xFFFF]

        if data_type == "int32":
            if value < 0:
                value += 4294967296
            return [(value >> 16) & 0xFFFF, value & 0xFFFF]

        return [value & 0xFFFF]

    async def async_write_register(self, register_key: str, value: float) -> None:
        """Write one reviewed IWR control with live availability and read-back checks."""
        if self._device_type != DeviceType.IWR or not is_permitted_control(
            register_key
        ):
            raise HomeAssistantError(
                "Dieses Register ist nicht für HA-Schreiben freigegeben"
            )
        if register_key not in self.register_map:
            raise HomeAssistantError(f"Unknown register: {register_key}")
        config = self.register_map[register_key]
        try:
            raw_value = validate_value(register_key, value, config)
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err
        register_words = [raw_value]
        address = config["address"]
        async with self._write_lock:
            if time.monotonic() - self._last_write_at < 5:
                raise HomeAssistantError(
                    "Bitte mindestens fünf Sekunden zwischen Änderungen warten"
                )
            zone = zone_number(register_key)
            if zone is not None:
                zone_config = self.register_map.get(f"zone{zone}_zone_type")
                if zone_config is None:
                    raise HomeAssistantError("Heizkreis ist nicht konfiguriert")
                zone_words = await self._read_registers(
                    zone_config["address"], 1, REG_HOLDING
                )
                allowed_types = permitted_zone_types(register_key)
                if zone_words is None or zone_words[0] not in allowed_types:
                    raise HomeAssistantError(
                        "Bedienelement passt nicht zum aktiven Heizkreis"
                    )
                try:
                    validate_zone_value(register_key, value, config, zone_words[0])
                except ValueError as err:
                    raise HomeAssistantError(str(err)) from err
                if register_key.endswith(
                    (
                        "dhw_comfort_setpoint",
                        "dhw_reduced_setpoint",
                        "dhw_holiday_setpoint",
                    )
                ):
                    limit_config = self.register_map[f"zone{zone}_max_flow_setpoint"]
                    limit_words = await self._read_registers(
                        limit_config["address"], 1, REG_HOLDING
                    )
                    limit = (
                        self._process_register_value(limit_words, limit_config)
                        if limit_words is not None
                        else None
                    )
                    if limit is None or value > limit:
                        raise HomeAssistantError(
                            "Sollwert überschreitet die aktuelle Warmwasser-Obergrenze"
                        )
            elif (
                register_key not in {
                    "backup_block_outdoor_temperature",
                    "dhw_minimum_heating_time",
                    "dhw_maximum_production_time",
                    "backup_stage_start_delay",
                    "ch_enabled",
                    "dhw_enabled",
                    "force_summer_mode",
                    "quiet_mode_level",
                    "quiet_start_time",
                    "quiet_end_time",
                }
                and SUBDEV_HYBRID not in self.active_sub_devices
            ):
                raise HomeAssistantError("Hybrid-Baugruppe ist nicht aktiv")

            current = await self._read_registers(address, 1, REG_HOLDING)
            if current is None or self._process_register_value(current, config) is None:
                raise HomeAssistantError("Parameter ist aktuell nicht lesbar")
            async with self._lock:
                try:
                    await self._connect()
                    result = await self._client.write_registers(
                        address=address, values=register_words, device_id=self._unit_id
                    )
                    if result.isError():
                        raise HomeAssistantError(
                            f"Modbus-Fehler beim Schreiben: {result}"
                        )
                except ModbusException as err:
                    await self._disconnect()
                    raise HomeAssistantError(
                        f"Modbus exception writing {register_key}: {err}"
                    ) from err
            self._last_write_at = time.monotonic()
            readback = await self._read_registers(address, 1, REG_HOLDING)
            if readback is None or readback[0] != raw_value:
                raise HomeAssistantError(
                    "Schreibwert konnte nicht bestätigt werden; Einstellung am Gerät prüfen"
                )
            await self.async_request_refresh()

    async def async_debug_read_registers(
        self, address: int, count: int, register_type: str
    ) -> list[int]:
        """Read raw register word(s) directly by address.

        Bypasses the register_map entirely: no decoding, scaling, or
        validation against known registers is applied. For the
        debug_read_register service only.
        """
        result = await self._read_registers(address, count, register_type)
        if result is None:
            raise HomeAssistantError(
                f"Failed to read {count} {register_type} register(s) "
                f"at address {address}"
            )
        return result

    async def async_debug_write_registers(
        self, address: int, values: list[int]
    ) -> list[int]:
        """Write raw register word(s) directly by address.

        DANGER: bypasses the register_map entirely — no writable flag,
        bounds checking, or scaling is applied. Writing an unexpected value
        to the wrong address can put the heat pump into an undefined or
        unsafe state. For the debug_write_register service only.
        """
        if READ_ONLY_BUILD:
            raise HomeAssistantError("This Brötje preview build is read-only")
        _LOGGER.warning(
            "DEBUG WRITE: writing raw values %s to holding register address %d",
            values,
            address,
        )
        async with self._lock:
            try:
                await self._connect()

                result = await self._client.write_registers(
                    address=address, values=values, device_id=self._unit_id
                )

                if result.isError():
                    raise HomeAssistantError(
                        f"Modbus write error at address {address}: {result}"
                    )

            except ModbusException as err:
                await self._disconnect()
                raise HomeAssistantError(
                    f"Modbus exception writing address {address}: {err}"
                ) from err

        readback = await self._read_registers(address, len(values), REG_HOLDING)
        await self.async_request_refresh()
        return readback if readback is not None else []

    async def async_shutdown(self) -> None:
        """Shutdown the coordinator."""
        await self._disconnect()
        await super().async_shutdown()
