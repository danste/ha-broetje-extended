"""Documented IWR registers and bounded appliance controls.

These definitions are generic. A sentinel response still means unavailable on a
particular device. Only individually validated entries are allowlisted for writing.
"""

from __future__ import annotations

from typing import Any, Final

from ..const import REG_HOLDING, SUBDEV_HYBRID

HYBRID_MODES: Final = {
    0: "disabled",
    1: "cost",
    2: "primary_energy",
    3: "co2",
}
BACKUP_TYPES: Final = {
    0: "none",
    1: "electric_one_stage",
    2: "electric_two_stage",
    3: "boiler",
}


def _register(address: int, data_type: str, scale: float = 1) -> dict[str, Any]:
    return {
        "address": address,
        "type": REG_HOLDING,
        "count": 1,
        "data_type": data_type,
        "scale": scale,
        # A vendor R/W marker is not a safety classification.
        "writable": False,
    }


IWR_VERIFIED_READ_REGISTERS: Final = {
    "dhw_minimum_heating_time": {
        **_register(477, "uint8"), "writable": True,
        "min": 0, "max": 10, "step": 1,
    },
    "dhw_maximum_production_time": {
        **_register(478, "uint8"), "writable": True,
        "min": 1, "max": 10, "step": 1,
    },
    "backup_type_appliance": _register(482, "uint8"),
    "backup_block_outdoor_temperature": {
        **_register(487, "int16", 0.01),
        "writable": True,
        "min": -10.0,
        "max": 20.0,
        "step": 0.1,
    },
    "backup_stage_start_delay": {
        **_register(488, "uint16"), "writable": True,
        "min": 0, "max": 600, "step": 1,
    },
    "quiet_mode_level": {
        **_register(490, "uint8"), "writable": True,
        "min": 0, "max": 5, "step": 1,
    },
    # HP094/095: the vendor maps one UINT8 word per time, 0..143 in ten-minute
    # units. Both locally observed words matched the corresponding HMI times.
    "quiet_start_time": {
        **_register(491, "uint8"), "writable": True,
        "min": 0, "max": 143, "step": 1,
    },
    "quiet_end_time": {
        **_register(492, "uint8"), "writable": True,
        "min": 0, "max": 143, "step": 1,
    },
}

_HYBRID_FIELDS: Final = {
    "mode": ("uint8", 1),
    "electricity_high_tariff": ("uint8", 1),
    "electricity_low_tariff": ("uint8", 1),
    "fossil_price": ("uint8", 1),
    "electricity_co2_heat": ("uint8", 1),
    "electricity_co2_dhw": ("uint8", 1),
    "fossil_co2": ("uint8", 1),
    # Vendor factor 0.01 yields a fraction; the HMI and HA show percent.
    "boiler_efficiency": ("uint8", 1),
    "primary_energy_cop_threshold": ("uint16", 0.01),
}

for _bank, _addresses in {
    "appliance": (464, 465, 466, 467, 468, 469, 470, 471, 472),
    # Keep the legacy key suffix for stable HA unique IDs. The XLSX sheet
    # calls this the Hybrid bank, not a backup-controller bank.
    "backup": (9221, 9222, 9223, 9224, 9225, 9226, 9227, 9228, 9229),
}.items():
    for (_field, (_dtype, _scale)), _address in zip(
        _HYBRID_FIELDS.items(), _addresses, strict=True
    ):
        IWR_VERIFIED_READ_REGISTERS[f"hybrid_{_field}_{_bank}"] = _register(
            _address, _dtype, _scale
        )

_DESCRIPTIONS: Final = {
    "dhw_minimum_heating_time": "Mindestdauer des Heizbetriebs vor einer Warmwasserbereitung; Stunden.",
    "dhw_maximum_production_time": "Längste erlaubte Dauer einer Warmwasserbereitung; Stunden.",
    "backup_type_appliance": "Art des zusätzlichen Wärmeerzeugers, z. B. Elektroheizung oder Heizkessel.",
    "backup_block_outdoor_temperature": "Bivalenztemperatur HP000: Oberhalb dieses Außenwerts bleibt der Zusatzerzeuger im normalen Heizbetrieb gesperrt. Herstellerbereich −10 bis +20 °C; HA-Schrittweite 0,1 °C (Display-Schrittweite nicht verifiziert). Das aktuelle Buswort steht im Attribut modbus_rohwert.",
    "backup_stage_start_delay": "Wartezeit vor dem Start der nächsten Zusatzerzeuger-Stufe im Heizbetrieb; Minuten.",
    "quiet_mode_level": "HP058: Vorgabe für den geräuschreduzierten Betrieb (0 = aus, 1–5 = Stufe). WARNUNG: Eine Änderung kann die Lautstärke und Leistung der Wärmepumpe beeinflussen.",
    "quiet_start_time": "HP094: Beginn des Leisemodus als Uhrzeit in 10-Minuten-Schritten. WARNUNG: Eine Änderung verschiebt den geräuschreduzierten Betrieb.",
    "quiet_end_time": "HP095: Ende des Leisemodus als Uhrzeit in 10-Minuten-Schritten. WARNUNG: Eine Änderung verschiebt den geräuschreduzierten Betrieb.",
    "mode": "Strategie, nach der die Hybridregelung zwischen Wärmepumpe und Zusatzerzeuger entscheidet.",
    "electricity_high_tariff": "Strompreis im Hochtarif (HP062) in Cent laut Anleitung; Displaybereich 1–250. Registerwert nur lesend; führende Bank und Schreibwirkung nicht verifiziert.",
    "electricity_low_tariff": "Strompreis im Niedertarif (HP063) in Cent laut Anleitung; Displaybereich 1–250. Registerwert nur lesend; führende Bank und Schreibwirkung nicht verifiziert.",
    "fossil_price": "Gaspreis je m³ oder Ölpreis je Liter (HP064) in Cent laut Anleitung; Displaybereich 1–250. Registerwert nur lesend; führende Bank und Schreibwirkung nicht verifiziert.",
    "electricity_co2_heat": "CO₂-Faktor für Strom im Heizbetrieb (HP065); Displaybereich 0–100. Die physikalische Einheit ist nicht belegt; Registerrohwert nur lesend.",
    "electricity_co2_dhw": "CO₂-Faktor für Strom bei der Warmwasserbereitung (HP066); Displaybereich 0–100. Die physikalische Einheit ist nicht belegt; Registerrohwert nur lesend.",
    "fossil_co2": "CO₂-Faktor für Gas oder Öl (HP067); Displaybereich 0–100. Die physikalische Einheit ist nicht belegt; Registerrohwert nur lesend.",
    "boiler_efficiency": "HP068: Wirkungsgrad in Prozent; Displaybereich 50–150 %. Die BLW-Split-C-Anleitung nennt HP068 nicht in der Hybridstrategie-Tabelle. Die verwandte Split-K-Anleitung nennt ihn Kesselwirkungsgrad im Hybridsystem; die Split-P-Anleitung nennt ihn nicht verwendet. Die Wirkung für diese konkrete Anlage ist daher ungeklärt. Nur lesend, nicht schreibbar.",
    "primary_energy_cop_threshold": "COP-Grenze HP054, oberhalb der die Wärmepumpe bei primärenergiegeführtem Hybridbetrieb freigegeben wird. Am Gerät 1,0–5,0 in 0,1-Schritten; nur lesend, Registerbank und Schreibwirkung ungeprüft.",
}

_DESCRIPTIONS_EN: Final = {
    "dhw_minimum_heating_time": "Minimum central-heating time before domestic hot-water production, in hours.",
    "dhw_maximum_production_time": "Maximum allowed domestic hot-water production time, in hours.",
    "backup_type_appliance": "Type of supplementary heat source, such as electric backup or boiler.",
    "backup_block_outdoor_temperature": "Bivalence temperature HP000: above this outdoor temperature, supplementary heat is blocked in normal heating. Manufacturer range −10 to +20 °C; HA step 0.1 °C (display step unverified). The current bus word is shown as modbus_rohwert.",
    "backup_stage_start_delay": "Delay before the next backup stage starts in central-heating mode, in minutes.",
    "quiet_mode_level": "HP058: requested low-noise level (0 = off, 1–5 = level). WARNING: changing this may affect heat-pump noise and capacity.",
    "quiet_start_time": "HP094: start of silent mode as a clock time in ten-minute steps. WARNING: changes shift the low-noise interval.",
    "quiet_end_time": "HP095: end of silent mode as a clock time in ten-minute steps. WARNING: changes shift the low-noise interval.",
    "mode": "Strategy used by the hybrid controller to choose between heat pump and backup heat source.",
    "electricity_high_tariff": "Configured high-tariff electricity price in cents according to the BLW Split C manual; register value. The permitted range for this appliance is undocumented.",
    "electricity_low_tariff": "Configured low-tariff electricity price in cents according to the BLW Split C manual; register value. The permitted range for this appliance is undocumented.",
    "fossil_price": "Configured gas price in cents per cubic metre or oil price in cents per litre according to the BLW Split C manual; register value. The permitted range for this appliance is undocumented.",
    "electricity_co2_heat": "Configured CO₂ factor for electricity in heating mode; vendor unit unspecified, raw value.",
    "electricity_co2_dhw": "Configured CO₂ factor for electricity in domestic-hot-water mode; vendor unit unspecified, raw value.",
    "fossil_co2": "Configured CO₂ factor for gas or oil; vendor unit unspecified, raw value.",
    "boiler_efficiency": "HP068: efficiency in percent, HMI range 50–150%. The BLW Split C hybrid-strategy table omits it; the related Split-K manual calls it boiler efficiency in the hybrid system, whereas the Split-P manual marks it unused. Its effect on this installation is unresolved. Read only; not writable.",
    "primary_energy_cop_threshold": "COP threshold HP054 for primary-energy hybrid mode; appliance display range 1.0–5.0 in 0.1 steps. Read only pending bank and write verification.",
}

IWR_VERIFIED_READ_SENSORS: Final[dict[str, dict[str, Any]]] = {}
for _key in IWR_VERIFIED_READ_REGISTERS:
    _field = _key.removeprefix("hybrid_").removesuffix("_appliance").removesuffix("_backup")
    _config: dict[str, Any] = {
        "register": _key,
        "translation_key": _key,
        "description_de": _DESCRIPTIONS.get(_key, _DESCRIPTIONS.get(_field)),
        "description_en": _DESCRIPTIONS_EN.get(_key, _DESCRIPTIONS_EN.get(_field)),
        "icon": "mdi:information-outline",
    }
    if _key.startswith("hybrid_"):
        if _key.endswith("_backup"):
            _config["description_de"] += (
                " Quelle: GTW-08-Hybrid-Bank (92xx); Vorrang bei Änderungen "
                "nicht nachgewiesen."
            )
            _config["description_en"] += (
                " Source: GTW-08 Hybrid bank (92xx); write authority unverified."
            )
        else:
            _config["description_de"] += (
                " Quelle: GTW-08-Gerätebank (46x/47x); kann die "
                "Hybrid-Bank spiegeln und ist standardmäßig ausgeblendet."
            )
            _config["description_en"] += (
                " Source: GTW-08 appliance bank (46x/47x); may mirror "
                "the Hybrid bank and is hidden by default."
            )
    if _key.endswith("_backup"):
        _config["sub_device"] = SUBDEV_HYBRID
    if _field == "mode":
        _config.update(device_class="enum", enum_map="iwr_hybrid_mode")
    elif _key == "backup_type_appliance":
        _config.update(device_class="enum", enum_map="iwr_backup_type")
    elif _key == "backup_block_outdoor_temperature":
        _config.update(device_class="temperature", unit="°C", state_class="measurement")
    elif _key in {"dhw_minimum_heating_time", "dhw_maximum_production_time"}:
        _config.update(device_class="duration", unit="h", state_class="measurement")
    elif _key == "backup_stage_start_delay":
        _config.update(device_class="duration", unit="min", state_class="measurement")
    elif _field == "boiler_efficiency":
        _config.update(unit="%", state_class="measurement")
    elif _field == "primary_energy_cop_threshold":
        _config["state_class"] = "measurement"
    # Keep prices as plain diagnostics: the manual supplies a tariff unit,
    # but the Modbus bank/scale has not been validated on this installation.
    IWR_VERIFIED_READ_SENSORS[_key] = _config

IWR_VERIFIED_READ_CLASSIFICATION: Final = {
    key: (None, True) if key in {
        "backup_block_outdoor_temperature",
        "dhw_minimum_heating_time",
        "dhw_maximum_production_time",
        "backup_stage_start_delay",
    } else (
        "diagnostic",
        not key.startswith("hybrid_") or key.endswith("_backup"),
    )
    for key in IWR_VERIFIED_READ_SENSORS
}
