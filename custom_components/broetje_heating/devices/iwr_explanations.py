"""Plain-language explanations for IWR values without dedicated help text."""

from __future__ import annotations

import re

_STATIC = {
    "gateway_device_type": "Kennung des angeschlossenen Gateways; dient der Geräteerkennung, nicht der Heizungsregelung.",
    "zone_count": "Anzahl der vom Gateway gemeldeten Regelzonen; nicht jede Zone muss in dieser Anlage aktiv sein.",
    "zones_disabled": "Anzahl erkannter, aber ausgeschalteter Zonen.",
    "zones_ch": "Anzahl der Zonen für Raumheizung.",
    "zones_ch_cooling": "Anzahl der Zonen, die Heizen und Kühlen unterstützen.",
    "zones_dhw": "Anzahl der Warmwasserzonen oder Speicher.",
    "zones_process_heat": "Anzahl der Zonen für Prozesswärme; bei normalen Heizkreisen meist nicht relevant.",
    "zones_swimming_pool": "Anzahl der Schwimmbadzonen; nur bei entsprechender Ausstattung relevant.",
    "zones_others": "Anzahl weiterer Zonentypen ohne eindeutige Zuordnung.",
    "control_power": "Leistungsanforderung einer externen Fernsteuerung; nur bei aktivierter Fernverwaltung relevant.",
    "control_temperature": "Temperaturanforderung einer externen Fernsteuerung; kein gemessener Temperaturwert.",
    "control_algorithm_type": "Legt fest, ob externe Temperatur- oder Leistungsanforderungen berücksichtigt werden.",
    "control_heat_demand_type": "Art der externen Wärmeanforderung, beispielsweise Standby, Heizen oder Kühlen.",
    "system_power": "Vom Gesamtsystem aktuell gemeldete Leistung; Einheit und Bedeutung gemäß Geräteprotokoll.",
    "cu_flow_temperature": "Am Hauptregler gemessene Vorlauftemperatur des Heizwassers.",
    "cu_return_temperature": "Am Hauptregler gemessene Rücklauftemperatur des Heizwassers.",
    "seasonal_mode": "Aktuelle saisonale Betriebsart der Regelung, etwa Sommer oder Winter.",
    "neutral_band": "Temperaturbereich zwischen Heiz- und Kühlfreigabe; verhindert häufiges Umschalten.",
    "exhaust_gas_temperature": "Gemessene Abgastemperatur des Zusatzerzeugers, falls ein Kessel angeschlossen ist.",
    "cooling_setpoint": "Aktuell angeforderte Solltemperatur für den Kühlbetrieb.",
    "relative_power": "Aktuelle Leistung als relativer Anteil der verfügbaren Geräteleistung.",
    "power_setpoint": "Von der Regelung angeforderter Leistungs-Sollwert; nicht die gemessene Leistung.",
    "ionization_current": "Ionisationsstrom zur Flammenüberwachung eines angeschlossenen Brenners.",
    "pump_speed": "Aktuelle Drehzahl der Geräte- oder Heizkreispumpe laut Regelung.",
    "actual_power": "Aktuell abgegebene Geräteleistung; kein Energiezähler.",
    "cop_threshold": "COP-Grenzwert für die Wahl des Wärmeerzeugers; nicht der aktuelle COP.",
    "hybrid_cop_threshold": "COP-Schwelle der Hybridregelung; beeinflusst die Wahl zwischen Wärmepumpe und Zusatzerzeuger.",
    "cascade_flow_temperature": "Vorlauftemperatur einer Kaskadenregelung; nur bei aktiver Kaskade relevant.",
    "cascade_return_temperature": "Rücklauftemperatur einer Kaskadenregelung; nur bei aktiver Kaskade relevant.",
    "mains_power_hours": "Betriebsstunden mit anliegender Netzversorgung.",
    "total_energy_consumed": "Gesamter vom System gezählter elektrischer Energieverbrauch.",
    "total_thermal_delivered": "Gesamte vom System abgegebene Wärmeenergie.",
    "energy_delivered_backup": "Vom Zusatzerzeuger abgegebene Energie laut Gerätezähler.",
    "cooling_enabled": "Zeigt, ob Kühlanforderungen grundsätzlich verarbeitet werden dürfen.",
    "cooling_forced": "Zeigt, ob der Kühlbetrieb unabhängig von der Automatik erzwungen wird.",
    "service_notification": "Status einer Wartungsmeldung des Geräts.",
    "hours_producing_since_service": "Betriebsstunden mit Wärmeerzeugung seit der letzten Wartungsrücksetzung.",
    "starts_since_service": "Anzahl der Wärmeerzeugerstarts seit der letzten Wartungsrücksetzung.",
    "devices_connected": "Anzahl der vom Gateway erkannten angeschlossenen Geräte.",
    "buffer_temp_bottom": "Temperatur am unteren Fühler eines vorhandenen Pufferspeichers.",
    "buffer_temp_top": "Temperatur am oberen Fühler eines vorhandenen Pufferspeichers.",
    "buffer_mode": "Aktuelle Betriebsart eines vorhandenen Pufferspeichers.",
    "buffer_heat_demand_power": "Leistungsanforderung des Pufferspeichers an den Wärmeerzeuger.",
    "buffer_heat_demand_setpoint": "Vom Pufferspeicher angeforderte Zieltemperatur.",
    "buffer_heat_demand_type": "Art der Wärmeanforderung des Pufferspeichers.",
    "demand_direct_zones": "Zeigt, ob direkte Heizkreise Wärme anfordern.",
    "demand_mixing_circuits": "Zeigt, ob Mischer-Heizkreise Wärme anfordern.",
    "demand_valves_open_safety": "Sicherheitsstatus der Ventilstellung bei einer Wärmeanforderung.",
    "demand_manual_heat": "Zeigt eine manuell ausgelöste Heizanforderung.",
    "demand_cooling_allowed": "Zeigt, ob eine Kühlanforderung aktuell freigegeben ist.",
    "demand_dhw_allowed": "Zeigt, ob eine Warmwasseranforderung aktuell freigegeben ist.",
    "demand_heat_engine_active": "Zeigt, ob ein Wärmeerzeuger für die aktuelle Anforderung aktiv ist.",
    "hp_defrost": "Zeigt, ob die Außeneinheit gerade abtaut.",
    "service_required": "Zeigt, ob das Gerät eine Wartung anfordert.",
    "error_present": "Zeigt, ob das Gerät einen aktuellen Fehler meldet.",
    "buffer_pump_state": "Betriebszustand der Pufferspeicherpumpe.",
}

_ZONE = {
    "activity": "Aktuell gewählte Aktivität des Zonen-Zeitprogramms; bestimmt den passenden Sollwert.",
    "operating_mode": "Aktueller tatsächlicher Betriebszustand der Zone; kann vom gewählten Steuerungsmodus abweichen.",
    "pump_hours": "Bisherige Betriebsstunden der Pumpe dieses Heizkreises.",
    "pump_starts": "Anzahl der bisherigen Starts der Pumpe dieses Heizkreises.",
    "function": "Erkannte hydraulische Funktion dieser Zone, etwa direkter oder gemischter Heizkreis.",
    "device_type": "Vom Gateway gemeldeter Gerätetyp des für diese Zone zuständigen Reglers.",
    "zone_type": "Erkannter Zonentyp: Heizkreis, Heiz-/Kühlkreis oder Warmwasserspeicher.",
    "swimming_pool_setpoint": "Zieltemperatur einer Schwimmbadzone; bei normalen Heizkreisen nicht anwendbar.",
    "process_heat_setpoint": "Zieltemperatur für Prozesswärme; bei normalen Heizkreisen nicht anwendbar.",
    "mixing_valve_shift": "Temperaturversatz zwischen berechnetem Sollwert und der Anforderung des Mischerkreises.",
    "mixing_valve_bandwidth": "Temperaturbereich, innerhalb dessen die Mischerregelung moduliert.",
    "process_heat_hysteresis": "Temperaturabstand für das Einschalten einer Prozesswärmeanforderung.",
    "process_heat_offset": "Temperaturabstand für das Ausschalten einer Prozesswärmeanforderung.",
    "process_heat_calorifier_raise": "Zusätzliche Vorlauftemperatur während einer Prozesswärmeanforderung.",
    "dhw_tank_temp_bottom": "Gemessene Temperatur am unteren Fühler des Warmwasserspeichers.",
    "dhw_tank_temp_top": "Gemessene Temperatur am oberen Fühler des Warmwasserspeichers.",
    "flow_measurement": "Zeigt an, ob in dieser Zone eine Vorlaufmessung vorhanden ist.",
    "heat_demand": "Zeigt an, ob diese Zone aktuell Wärme anfordert.",
    "mixing_valve_opening": "Aktuelle Öffnung des Mischerventils dieser Zone.",
    "swimming_pool_pump": "Betriebszustand der Pumpe einer Schwimmbadzone.",
    "electrical_backup_output": "Ausgangssignal für die elektrische Zusatzheizung dieser Zone.",
}

_STATUS = {
    "flame_on": "Flamme des angeschlossenen Brenners erkannt.",
    "heat_pump_on": "Wärmepumpe ist aktuell in Betrieb.",
    "backup1_on": "Erste Zusatzheizstufe ist aktuell eingeschaltet.",
    "backup2_on": "Zweite Zusatzheizstufe ist aktuell eingeschaltet.",
    "dhw_backup_on": "Zusatzerzeuger unterstützt aktuell die Warmwasserbereitung.",
    "service_required": "Wartung wird aktuell angefordert.",
    "power_down_needed": "Die Regelung fordert ein Herunterfahren des Geräts an.",
    "water_pressure_low": "Der gemessene Anlagendruck liegt unter der Geräteschwelle.",
}

_OUTPUT = {
    "pump": "Ausgang für die Geräte- oder Heizkreispumpe ist aktiv.",
    "3way_valve_open": "Ausgang zum Öffnen des Dreiwegeventils ist aktiv.",
    "3way_valve": "Status des Dreiwegeventils laut Regler.",
    "3way_valve_closed": "Ausgang zum Schließen des Dreiwegeventils ist aktiv.",
    "dhw_active": "Reglerausgang für Warmwasserbereitung ist aktiv.",
    "ch_active": "Reglerausgang für Raumheizung ist aktiv.",
    "cooling_active": "Reglerausgang für Kühlung ist aktiv.",
}


def describe_iwr_entity(key: str) -> str | None:
    """Return an installation-neutral explanation for a known IWR entity."""
    if key in _STATIC:
        return _STATIC[key]
    zone = re.fullmatch(r"zone\d+_(.+)", key)
    if zone:
        return _ZONE.get(zone.group(1))
    board = re.fullmatch(r"board\d+_(.+)", key)
    if board:
        return {
            "device_type": "Gerätetyp dieser angeschlossenen Baugruppe; technische Diagnose.",
            "software_version": "Softwareversion dieser angeschlossenen Baugruppe.",
            "config_table_version": "Version der Parametertabelle dieser Baugruppe.",
            "hardware_version": "Hardwareversion dieser angeschlossenen Baugruppe.",
            "article_number": "Artikelkennung dieser angeschlossenen Baugruppe; keine Einstellgröße.",
            "error_code": "Aktueller Fehlercode dieser Baugruppe; Bedeutung im Gerätehandbuch nachschlagen.",
            "error_severity": "Schweregrad des aktuellen Baugruppenfehlers.",
        }.get(board.group(1))
    if key.startswith("status_"):
        return _STATUS.get(key.removeprefix("status_"))
    if key.startswith("output_"):
        return _OUTPUT.get(key.removeprefix("output_"))
    for prefix, label in (
        ("energy_consumed_", "Elektrischer Energieverbrauch"),
        ("thermal_delivered_", "Abgegebene Wärmeenergie"),
        ("backup1_", "Erste Zusatzheizstufe"),
        ("backup2_", "Zweite Zusatzheizstufe"),
    ):
        if key.startswith(prefix):
            return f"{label}: Zählerwert für {key.removeprefix(prefix).replace('_', ' ')}."
    return None


def unreleased_write_warning(key: str) -> str | None:
    """Explain why a vendor-R/W parameter remains read-only in HA."""
    if key.startswith("hybrid_"):
        return (
            "WARNUNG: Hersteller nennt R/W, aber die führende Registerbank, "
            "Skalierung oder Anlagenabhängigkeit ist für HA-Schreiben nicht verifiziert."
        )
    if re.fullmatch(r"zone\d+_(holiday_start|holiday_end|temporary_mode_end|program\d+_day\d+)", key):
        return (
            "WARNUNG: Hersteller nennt R/W; für diesen mehrteiligen Zeitwert "
            "fehlen ein verifizierter Schreib-Encoder und ein sicherer Abgleich."
        )
    suffixes = (
        "comfort_setpoint_", "holiday_setpoint", "temporary_setpoint",
        "heating_curve_", "fixed_flow_setpoint", "heating_control_strategy",
        "max_preheat_time", "pump_post_run", "mixing_valve_",
        "dhw_antilegionella_setpoint", "dhw_calorifier_",
    )
    zone = re.fullmatch(r"zone\d+_(.+)", key)
    if zone and zone.group(1).startswith(suffixes):
        return (
            "WARNUNG: Laut Hersteller grundsätzlich R/W; zulässige Display-Grenzen, "
            "Schrittweite oder Abhängigkeiten sind für diesen Kreis nicht vollständig verifiziert. "
            "In HA derzeit nur lesbar."
        )
    if key in {
        "summer_winter_threshold", "neutral_band", "frost_protection_threshold",
        "cooling_enabled", "cooling_forced", "control_power",
        "control_temperature", "control_algorithm_type", "control_heat_demand_type",
    }:
        return (
            "WARNUNG: Hersteller nennt R/W; gültige Grenzen und Auswirkungen "
            "auf die gesamte Anlage sind noch nicht vollständig verifiziert. "
            "In HA derzeit nur lesbar."
        )
    return None
