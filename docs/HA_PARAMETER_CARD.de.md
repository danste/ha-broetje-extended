# HA-Parameteransicht mit dauerhaft sichtbaren Erklärungen

Die normale Home-Assistant-Entitätenkarte zeigt das Attribut `beschreibung`
nicht dauerhaft. Diese Integration liefert deshalb die optionale Karte
`broetje-parameter-card.js`. Sie zeigt Name, aktuellen Wert und Erklärung in
einer Zeile; „Einstellung öffnen“ öffnet für Zahlen und Auswahlen die normale
HA-Bedienoberfläche. Ohne diese Dashboard-Karte bleiben die Erklärungen in den
Entitätsdetails abrufbar, aber nicht ständig sichtbar.

Nach Installation von Version 0.4.17b1 und HA-Neustart unter **Einstellungen →
Dashboards → Ressourcen** die JavaScript-Ressource
`/local/broetje_heatpump/broetje-parameter-card.js?v=0.4.17b1` als
**JavaScript-Modul** ergänzen. Dann eine manuelle Dashboard-Karte anlegen:

```yaml
type: custom:broetje-parameter-card
title: Brötje – wichtigste Einstellungen
entities:
  - number.brotje_zone_1_zone_1_room_setpoint
  - select.brotje_zone_1_zone_1_control_mode
  - number.brotje_zone_2_zone_2_dhw_comfort_setpoint
  - number.brotje_zone_2_zone_2_dhw_reduced_setpoint
  - number.brotje_zone_2_zone_2_dhw_holiday_setpoint
  - select.brotje_iwr_gtw_08_hybrid_dhw_mode
  - number.brotje_zone_3_zone_3_room_setpoint
  - select.brotje_zone_3_zone_3_control_mode
```

Die Kennungen stammen aus einem früheren HA-Snapshot und können bei manuellen
Umbenennungen abweichen. Ohne `entities` zeigt die Karte alle geladenen
Zahlen, Auswahlen und Sensoren mit einem `beschreibung`-Attribut. Für Werte ohne
Beschreibung zeigt sie ausdrücklich „Keine Beschreibung hinterlegt“.

## Schreibfreigabe dieses Entwicklungsstands

Nur folgende IWR-Register sind als Standard-Bedienelemente freigegeben:

| Funktion | Register | Prüfung |
|---|---|---|
| Manuelle Raumtemperatur | 664 + 512 je Zone | Nur Heiz-/Kühlzone, 5–30 °C, 0,5 °C |
| Zonen-Betriebsart | 649 + 512 je Zone | Nur aktiver Kreis, dokumentierte Werte 0–2 |
| Gewähltes Zeitprogramm | 688 + 512 je Zone | Nur aktiver Kreis, Programm 1–3; Schaltzeiten bleiben unverändert |
| TWW Komfort / Reduziert / Ferien | 665–667 + 512 je Zone | Nur Warmwasserzone, 10–80 °C, 0,5 °C |
| TWW ECO / Komfort | 479 | Nur bei erkanntem Hybrid-Zusatzerzeuger, Werte 0/1 |

**Wichtige Einordnung:** Die Zahlenbereiche 5–30 °C und 10–80 °C sowie die
Schrittweite 0,5 °C sind derzeit HA-Schutzgrenzen aus der Integration. Die
Videos zeigen die aktuellen Werte und die Bearbeitbarkeit, aber keine
vollständigen Display-Minima/-Maxima oder Schrittweiten. Daher kennzeichnet HA
den `hmi_wertebereich` dieser Zahlen ausdrücklich als **nicht verifiziert**;
die Parameterkarte zeigt diese Kennzeichnung dauerhaft. Diese Grenzen sind
nicht als exakte Gerätespezifikation zu interpretieren. Die Enum-Werte der
Betriebsarten und Zeitprogrammauswahl sind dagegen in der Registerliste
explizit beschrieben.

Vor jedem Schreiben werden Zonentyp und aktueller Registerwert neu gelesen.
Der Schreibwert wird auf Grenzen, Schrittweite, Datenbreite und exakte
Skalierung geprüft. Nach dem Schreiben muss derselbe Rohwert zurückgelesen
werden; sonst meldet HA einen Fehler. Zwischen Änderungen liegen mindestens
fünf Sekunden. Der Debug-Schreibdienst bleibt gesperrt. **Es wurde kein
Schreibvorgang an der realen Heizung getestet.**

Die Videos zeigen weitere am Display bedienbare Installateurparameter, unter
anderem Heizkurve, maximale Vorlauftemperatur, Bivalenz, Hybridpreise,
Pumpengrenzen, Sperreingänge, Legionellenschutz und Zeitprogramme. Diese sind
derzeit nicht als HA-Schreibbefehle freigegeben: Für sie fehlen teils genaue
HMI-Grenzen, Auswirkungen/Abhängigkeiten, eine geprüfte Bank-Zuordnung oder
ein sicheres mehrteiliges Schreibverfahren. Lesbare Werte bleiben Sensoren.
Zeitprogramme und Ferien-Zeitstempel sind nur lesend; leere Blöcke bleiben
nicht verfügbar. Änderungen dieser Funktionen gehören in eine separat
geprüfte Ausbaustufe, nicht in eine pauschale Registerfreigabe.
