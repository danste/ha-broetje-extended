"""Additional documented GTW-08 read-only diagnostics.

Generic register definitions only: a device may still return a sentinel.
No register in this module is writable, even where the vendor lists R/W.
"""

from __future__ import annotations

from typing import Any, Final

from ..const import REG_HOLDING, SUBDEV_HYBRID

# sheet, address, words, type, scale, unit, criticality, German name,
# German explanation, English name. "safety" and "control" are always opt-in.
_STATIC: Final = (
    ("s2", 1, 10, "string", 1, None, None, "Herstellerkennung", "Vom Gateway gemeldeter Hersteller-Code; keine Seriennummer.", "Manufacturer code"),
    ("s2", 12, 1, "uint8", 1, None, "control", "Alternative Modbus-Zuordnung", "Ändert die Bedeutung des externen Wärmebedarfsregisters; nur Rohwert, keinesfalls als Schalter verwenden.", "Alternative Modbus mapping"),
    ("s3", 197, 1, "uint8", 1, None, None, "Pufferspeicher vorhanden", "0 = nein, 1 = ja; vom Gerät gemeldete Pufferspeicher-Erkennung.", "Buffer tank present"),
    ("s3", 198, 1, "uint8", 1, None, None, "Kaskadenrolle", "0 = keine Kaskade, 1 = Master, 2 = Slave; beschreibt nur die erkannte Rolle.", "Cascade role"),
    ("s3", 200, 1, "uint8", 1, None, "safety", "Erkennungs-Reset (Status)", "Rücklesewert eines Befehls zum Zurücksetzen der Geräteerkennung. Niemals aus diesem Sensor heraus auslösen.", "Discovery reset status"),
    ("s4", 260, 1, "int16", 0.01, "°C", "safety", "Externer Wärmebedarf: Solltemperatur", "Fernverwaltungs-Sollwert für Wärme- oder Kühlbedarf; direkte Beeinflussung der Regelung möglich. Nur lesend.", "External heat demand setpoint"),
    ("s4", 276, 1, "uint8", 1, None, None, "Sonderstatus (Bitfeld)", "Roh-Bitfeld: Bit 0 Abschaltung, 1 Heizen, 2 Kühlen, 3 Estrichtrocknung, 4 elektrisch, 5 Frostschutz, 6 Sommer/Winter, 7 Neutralband.", "Special status bitfield"),
    ("s4", 288, 2, "uint32", 1, None, None, "Brennerstarts gesamt", "Anzahl der Starts des Brenners laut Geräte-Zähler.", "Burner starts"),
    ("s4", 290, 2, "uint32", 1, "h", None, "Brennerlaufzeit gesamt", "Betriebsstunden des Brenners laut Geräte-Zähler.", "Burner operating hours"),
    ("s4", 292, 1, "uint16", 1, None, None, "Betrieb nach Wartung (Rohwert)", "Geräteaktivität seit der letzten Wartung; Herstellerangabe „2Hours“ ist nicht eindeutig skaliert.", "Operation since service, raw"),
    ("s4", 293, 2, "uint32", 1, None, None, "Verdichterstarts nach Wartung", "Erfolgreiche Verdichterstarts seit der letzten Wartung.", "Compressor starts since service"),
    ("s4", 295, 2, "uint32", 1, None, None, "Starts Zusatzstufe 1", "Startzähler des ersten Zusatzerzeugers.", "Backup stage 1 starts"),
    ("s4", 297, 2, "uint32", 1, None, None, "Laufzeit Zusatzstufe 1 (Rohwert)", "Zähler der ersten Zusatzstufe; die Herstellerliste nennt keine gesicherte Zeiteinheit.", "Backup stage 1 runtime, raw"),
    ("s4", 299, 2, "uint32", 1, None, None, "Starts Zusatzstufe 2", "Startzähler des zweiten Zusatzerzeugers.", "Backup stage 2 starts"),
    ("s4", 301, 2, "uint32", 1, "h", None, "Laufzeit Zusatzstufe 2", "Betriebsstunden der zweiten Zusatzstufe laut Herstellerliste.", "Backup stage 2 operating hours"),
    ("s4", 303, 2, "uint32", 1, "h", None, "Gerätebetriebsstunden", "Gesamtdauer, während der das Gerät aktiv war.", "Appliance operating hours"),
    ("s4", 340, 1, "uint8", 1, None, None, "HMI-Statusfeld 1", "Roh-Bitfeld für die Anzeige am Gerät; einzelne Bits sind nicht ausreichend dokumentiert.", "HMI status field 1"),
    ("s4", 341, 1, "uint8", 1, None, None, "HMI-Statusfeld 2", "Roh-Bitfeld für die Anzeige am Gerät; einzelne Bits sind nicht ausreichend dokumentiert.", "HMI status field 2"),
    ("s4", 342, 1, "uint8", 1, None, None, "HMI-Statusfeld 3", "Roh-Bitfeld für die Anzeige am Gerät; einzelne Bits sind nicht ausreichend dokumentiert.", "HMI status field 3"),
    ("s5", 416, 1, "uint8", 0.01, None, None, "Interner Wärmebedarf: Leistung", "Interner Leistungsbedarf mit Herstellerfaktor 0,01; die physikalische Einheit ist nicht eindeutig angegeben.", "Internal heat demand power"),
    ("s5", 417, 1, "int16", 0.01, "°C", None, "Interner Wärmebedarf: Solltemperatur", "Vom Gerät intern angeforderte Temperatur für den aktuellen Wärmebedarf.", "Internal heat demand temperature"),
    ("s5", 418, 1, "uint8", 1, None, None, "Art des internen Wärmebedarfs", "Kennung des Bedarfs: z. B. Warmwasser, Heizen, Kühlen oder Estrichtrocknung; Werte siehe Herstellerdokumentation.", "Internal heat demand type"),
    ("s5", 458, 1, "uint16", 0.01, "°C", None, "System-Vorlaufsollwert", "Vorlaufsolltemperatur des Gesamtsystems einschließlich Zusatzerzeuger.", "System flow temperature setpoint"),
    ("s5", 473, 1, "uint8", 1, None, "safety", "Sperreingang 1: Kontaktlogik", "0 = offen, 1 = geschlossen; legt die Wirkrichtung des Sperreingangs fest. Nur lesend.", "Blocking input 1 contact logic"),
    ("s5", 474, 1, "uint8", 1, None, "safety", "Sperreingang 2: Kontaktlogik", "0 = offen, 1 = geschlossen; legt die Wirkrichtung des zweiten Sperreingangs fest. Nur lesend.", "Blocking input 2 contact logic"),
    ("s5", 475, 1, "uint8", 1, None, "safety", "Sperreingang 2: Funktion", "Funktion des zweiten Sperreingangs, z. B. Vollsperre, Teil-Sperre oder Smart Grid. Nur lesend.", "Blocking input 2 function"),
    ("s5", 476, 1, "uint8", 1, None, "safety", "Sperreingang: Funktion", "Globale Sperrfunktion; kann Wärmepumpe und Zusatzerzeuger beeinflussen. Nur lesend.", "Blocking input function"),
    ("s5", 480, 1, "uint8", 1, None, None, "Aktueller Leisemodus", "Aktive Stufe des geräuschreduzierten Wärmepumpenbetriebs (0 = aus, 1–5 = Stufe).", "Current silent mode"),
    ("s5", 489, 1, "int16", 0.01, "°C", "safety", "Wärmepumpen-Sperrtemperatur unten", "Unterhalb dieser Außentemperatur stoppt die Wärmepumpe. Nicht mit der Zusatzerzeuger-Sperrtemperatur verwechseln.", "Heat-pump low-temperature stop"),
    ("s5", 490, 1, "uint8", 1, None, "control", "Leisemodus-Vorgabe", "Konfigurierte Leisemodus-Stufe (0 = aus, 1–5 = Stufe); regelungsrelevant, nur lesend.", "Silent mode setting"),
    ("s5", 491, 1, "uint8", 1, None, "control", "Leisemodus-Startzeit (Rohwert)", "Beginn der Leisemodus-Zeitspanne; ein Rohschritt entspricht laut Display und lokalem Abgleich zehn Minuten. Nur lesend, Schreibkodierung nicht geprüft.", "Silent mode start time, raw"),
    ("s5", 492, 1, "uint8", 1, None, "control", "Leisemodus-Endzeit (Rohwert)", "Ende der Leisemodus-Zeitspanne; ein Rohschritt entspricht laut Display und lokalem Abgleich zehn Minuten. Nur lesend, Schreibkodierung nicht geprüft.", "Silent mode end time, raw"),
    ("s5", 493, 2, "uint32", 1, None, None, "Pumpenstarts gesamt", "Gesamtzähler der Starts der Geräte-Pumpe.", "Total pump starts"),
    ("s6", 530, 1, "uint16", 1, None, None, "Aktueller Fehlercode", "Generischer Fehlercode des Geräts; die genaue Bedeutung ist vom Gerätemodell abhängig.", "Current generic error code"),
    ("s9", 7207, 1, "uint16", 1, None, None, "Benötigte Wärmeerzeuger (Rohwert)", "Kodierte Liste der Wärmeerzeuger für den aktuellen Wärmebedarf; Bit-/Listenformat nicht verifiziert.", "Required generators, raw"),
    ("s9", 7208, 1, "uint16", 1, None, None, "Temporäre Erzeuger-Reihenfolge (Rohwert)", "Gespeicherte Reihenfolge der Wärmeerzeuger; Kodierung nicht verifiziert.", "Temporary generator order, raw"),
    ("s12", 9200, 1, "int16", 0.01, "°C", None, "Zusatzerzeuger: Vorlauftemperatur", "Gemessene Vorlauftemperatur in der Zusatzerzeuger-Bank.", "Backup flow temperature"),
    ("s12", 9202, 1, "uint16", 0.01, "°C", None, "Zusatzerzeuger: Warmwassersollwert", "Interner Sollwert für die Warmwasserbereitung in der Zusatzerzeuger-Bank.", "Backup hot-water setpoint"),
    ("s12", 9203, 1, "uint8", 0.1, "bar", None, "Zusatzerzeuger: Wasserdruck", "Gemeldeter Anlagendruck in der Zusatzerzeuger-Bank.", "Backup water pressure"),
    ("s12", 9204, 1, "uint8", 1, None, None, "Zusatzerzeuger: Hauptstatus", "Hauptstatus der Zusatzerzeuger-Bank; Code abhängig vom Gerät.", "Backup main status"),
    ("s12", 9205, 1, "uint8", 1, None, None, "Zusatzerzeuger: Unterstatus", "Detailstatus der Zusatzerzeuger-Bank; Code abhängig vom Gerät.", "Backup substatus"),
    ("s12", 9206, 2, "uint32", 1, None, None, "Zusatzerzeuger: Starts", "Zähler der Brenner- oder Verdichterstarts in der Zusatzerzeuger-Bank.", "Backup burner or compressor starts"),
    ("s12", 9208, 2, "uint32", 1, "h", None, "Zusatzerzeuger: Brennerlaufzeit", "Betriebsstunden des Brenners in der Zusatzerzeuger-Bank.", "Backup burner hours"),
    ("s12", 9210, 2, "uint32", 1, "h", None, "Zusatzerzeuger: Betriebsstunden", "Aktive Betriebsstunden in der Zusatzerzeuger-Bank.", "Backup operating hours"),
    ("s12", 9212, 2, "uint32", 1, "kWh", None, "Zusatzerzeuger: Heizenergieverbrauch", "Energieverbrauch für den Heizbetrieb in der Zusatzerzeuger-Bank.", "Backup heating energy consumed"),
    ("s12", 9214, 2, "uint32", 1, "kWh", None, "Zusatzerzeuger: Warmwasserenergieverbrauch", "Energieverbrauch für die Warmwasserbereitung in der Zusatzerzeuger-Bank.", "Backup hot-water energy consumed"),
    ("s12", 9216, 1, "uint16", 0.01, "°C", None, "Zusatzerzeuger: System-Vorlaufsollwert", "System-Solltemperatur einschließlich Zusatzheizung in der Zusatzerzeuger-Bank.", "Backup system flow setpoint"),
    ("s12", 9217, 1, "uint16", 0.001, None, None, "Zusatzerzeuger: Pumpendrehzahl (skaliert)", "Pumpendrehzahl mit Herstellerfaktor 0,001; Anzeigeeinheit nicht verifiziert.", "Backup pump speed, scaled"),
    ("s12", 9220, 1, "uint8", 1, None, None, "Zusatzerzeuger: Wartung nötig", "0 = nein, 1 = ja; Wartungsanforderung der Zusatzerzeuger-Bank.", "Backup service required"),
    ("s13", 21020, 1, "uint8", 1, None, "safety", "Kommunikationsfehler: Bedarfsmodus", "Legt fest, ob bei Kommunikationsausfall der letzte Wärmebedarf erhalten oder ein Ersatzbedarf genutzt wird. Nur lesend.", "Communication-loss demand mode"),
    ("s13", 21021, 1, "uint8", 1, None, "safety", "Kommunikationsfehler: Ersatzstrategie", "Strategie bei Ausfall der Kommunikation; kann Heiz- und Kühlbetrieb beeinflussen. Nur lesend.", "Communication-loss fallback strategy"),
    ("s13", 21022, 1, "uint8", 1, "min", "safety", "Ersatzbetrieb: Haltezeit", "Dauer, für die ein Wärmebedarf im Ersatzbetrieb gehalten wird; Minuten.", "Fallback demand hold time"),
    ("s13", 21023, 1, "uint8", 1, "%", "safety", "Ersatzbetrieb: Leistungs-Sollwert", "Leistungsanforderung bei Kommunikationsausfall; nur lesend.", "Fallback power setpoint"),
    ("s13", 21024, 1, "int16", 1, "°C", "safety", "Ersatzbetrieb: Temperatur-Sollwert", "Temperaturanforderung bei Kommunikationsausfall; nur lesend.", "Fallback temperature setpoint"),
    ("s13", 21025, 1, "uint8", 1, None, "safety", "Ersatzbetrieb: Bedarfsart", "0 = aus, 1 = Temperaturregelung, 2 = Leistungsregelung; nur lesend.", "Fallback demand type"),
    ("time", 350, 3, "cia_time_of_day", 1, None, None, "Gerätezeit", "Lokale Uhrzeit der Heizungsregelung ohne Zeitzoneninformation; Null- oder Ungültigwert bleibt leer.", "Appliance clock"),
)

_ZONE_FIELDS: Final = (
    (642, 3, "string", 1, None, None, "Zonenkurzname", "Kurzer Name des separat geregelten Heiz-, Kühl- oder Warmwasserkreises.", "Zone short name"),
    (646, 1, "uint8", 1, None, None, "Zonen-Eigentümerinstanz", "Geräteinstanz, welche diese Zone laut Erkennungstabelle verwaltet; technische Diagnose.", "Zone owner instance"),
    (981, 1, "uint16", 0.01, "°C", "control", "Kühl-Vorlaufsollwert", "Von der Zone angeforderte Vorlauftemperatur im Kühlbetrieb; nur bei Kühlzonen sinnvoll und nur lesend.", "Cooling flow setpoint"),
)

_RAW_HEX: Final = {276, 340, 341, 342}
_OPT_IN: Final = {1, 7207, 7208, 340, 341, 342}
_COUNTERS: Final = {288, 290, 293, 295, 297, 299, 301, 303, 493, 9206, 9208, 9210, 9212, 9214}


def build_additional_read_config(zones: list[int]) -> tuple[dict, dict, dict]:
    """Build generic read-only register and entity maps for active zone numbers."""
    registers: dict[str, dict[str, Any]] = {}
    sensors: dict[str, dict[str, Any]] = {}
    classification: dict[str, tuple[str, bool]] = {}

    def add(sheet: str, address: int, count: int, dtype: str, scale: float,
            unit: str | None, criticality: str | None, name_de: str,
            description_de: str, name_en: str, zone: int | None = None) -> None:
        key = "appliance_time" if sheet == "time" else f"xlsx_{sheet}_{address}"
        if key in registers:
            raise ValueError(f"Duplicate IWR register: {key}")
        registers[key] = {
            "address": address,
            "type": REG_HOLDING,
            "count": count,
            "data_type": dtype,
            "scale": scale,
            "writable": False,
        }
        prefix = {"safety": "⚠ ", "control": "⚙ "}.get(criticality, "")
        icon = {"safety": "mdi:alert", "control": "mdi:tune-variant"}.get(
            criticality, "mdi:information-outline"
        )
        sensor: dict[str, Any] = {
            "register": key,
            "translation_key": None,
            "name_de": prefix + name_de,
            "name_en": prefix + name_en,
            "description_de": description_de,
            "description_en": name_en + "; documented read-only diagnostic display.",
            "criticality": criticality,
            "icon": icon,
        }
        if unit:
            sensor["unit"] = unit
            if unit == "°C":
                sensor["device_class"] = "temperature"
            elif unit == "bar":
                sensor["device_class"] = "pressure"
            elif unit == "kWh":
                sensor["device_class"] = "energy"
            elif unit in {"h", "min"}:
                sensor["device_class"] = "duration"
            if not criticality and dtype not in {"string", "cia_time_of_day"}:
                sensor["state_class"] = "measurement"
        if address in _RAW_HEX:
            sensor["value_format"] = "hex"
        if address in _COUNTERS:
            sensor["state_class"] = "total_increasing"
        if sheet == "s12":
            sensor["sub_device"] = SUBDEV_HYBRID
        if zone is not None:
            sensor["zone_number"] = zone
            sensor["name_de"] = f"Zone {zone}: {sensor['name_de']}"
            sensor["name_en"] = f"Zone {zone}: {sensor['name_en']}"
        sensors[key] = sensor
        classification[key] = ("diagnostic", not criticality and address not in _OPT_IN)

    for row in _STATIC:
        add(*row)
    for zone in zones:
        if not 1 <= zone <= 12:
            raise ValueError(f"Invalid IWR zone: {zone}")
        for base, count, dtype, scale, unit, criticality, name_de, description_de, name_en in _ZONE_FIELDS:
            add("s7", base + (zone - 1) * 512, count, dtype, scale,
                unit, criticality, name_de, description_de, name_en, zone)
    return registers, sensors, classification
