# Dokumentierte Parameterbereiche für BLW Split 6–16 C (EHC-04)

**Modellquelle:** [Brötje, Installations- und Wartungsanleitung BLW Split 6–16 C, 7685648 v08](https://polo.broetje.de/pdf/not-7685648-08.pdf). Das Titelblatt nennt BLWSI1116OHC; die technische Tabelle ordnet diesem Innenmodul auch AWHP 11 TR-2 zu. Die beiden Modellbezeichnungen sind auf den bereitgestellten Typenschildern erkennbar. Keine Seriennummer oder andere individuelle Typenschilddaten gehören in dieses Dokument. Das genaue Firmware-Release und viele HMI-Schrittweiten sind nicht belegt. Vor zusätzlichen HA-Schreibfreigaben bleiben Registerbank, Skalierung und Abhängigkeiten zu prüfen.

## Direkt in der Anleitung für BLW Split C beziffert

| Parameter | Dokumentierter Bereich | Status in HA |
|---|---|---|
| CP000, maximaler Vorlauf CIRCA | 7–90 °C für Heizkreis A; angegebene Werkseinstellung bei hydraulischem Zusatzerzeuger 75 °C | Schreibbar nur für direkten Heizkreis A; WARNUNG in HA |
| Maximaler Vorlauf CIRCB (Mischerheizkreis) | 7–95 °C laut Einstellbildschirm am konkreten Gerät; Registerskalierung separat lokal abgeglichen | Schreibbar nur für Mischerheizkreis; WARNUNG in HA, kein Live-Schreibtest |
| CP070, Nacht-Sollwert | 5–30 °C | Schreibbar für Heizkreise; WARNUNG in HA |
| CP240, Raumfühlereinfluss | 0–10 | Lesend |
| DP046, maximale TWW-Temperatur | 10–70 °C | Lesend |
| DP047, maximale TWW-Dauer | 1–10 h | Schreibbar; WARNUNG in HA |
| DP048, Mindest-Heizdauer vor TWW | 0–10 h | Schreibbar; WARNUNG in HA |
| DP120, TWW-Hysterese | 0–40 °C | Schreibbar nur für Warmwasserzone; WARNUNG in HA |
| DP090/100, Start-/Stoppverzögerung des TWW-Zusatzerzeugers | jeweils 0–120 min | HMI-Bereich belegt; HA-Registerzuordnung nicht verifiziert |
| DP110, Verzögerung bis zur nächsten TWW-Zusatzstufe | 0–255 min | HMI-Bereich belegt; HA-Registerzuordnung nicht verifiziert |
| DP213, Nachlaufzeit der Warmwasserpumpe | 0–99 min | HMI-Bereich belegt; HA-Registerzuordnung nicht verifiziert |
| HP000, Bivalenztemperatur | −10–20 °C | In HA schreibbar: Register 487 (INT16, 0,01 °C), HA-Schrittweite 0,1 °C. Display-Schrittweite und Abgleich mit dem aktuellen Buswert sind noch offen; kein Live-Schreibtest. |
| HP030, Generator-Startverzögerung | 0 = Automatik oder 1–600 min | Schreibbar; WARNUNG in HA |
| HP031, Generator-Stoppverzögerung | 0–600 min laut Einstellbildschirm am konkreten Gerät | Keine eindeutige GTW-08-Registerzuordnung; nur HMI-Nachweis |
| HP054, COP-Grenzwert | 1,0–5,0; Schritt 0,1 laut Einstellbildschirm am konkreten Gerät | Lesend; Registerbank und Schreibwirkung nicht verifiziert |
| HP062–064, Strom- und Gas-/Ölpreise | jeweils 1–250 laut Einstellbildschirmen am konkreten Gerät; Schritt 1 | Lesend; Registerbank und Schreibwirkung nicht verifiziert |
| HP065–067, CO₂-Faktoren | jeweils 0–100 laut Einstellbildschirmen am konkreten Gerät; Schritt 1 | Lesend; Registerbank und Schreibwirkung nicht verifiziert |
| HP068, Wirkungsgrad laut Display | 50–150 % laut Einstellbildschirm am konkreten Gerät | Hybrid-Bank lesbar, nicht schreibbar; Gerätebank standardmäßig deaktiviert. Die BLW-Split-C-Anleitung erwähnt HP068 nicht in der Hybridstrategie-Tabelle. Die [BLW-Split-K-Anleitung, S. 96](https://polo.broetje.de/pdf/7682766.pdf#page=96) nennt „Kesselwirkungsgrad im Hybridsystem“; die [BLW-Split-P-Anleitung, S. 82](https://polo.broetje.de/pdf/not-7684558-06.pdf#page=82) sagt „Nicht verwendet“. Die Regelwirkung dieser Anlage ist damit ungeklärt. |
| HP058, Leisemodus-Stufe | Aus oder Stufe 1–5 laut GTW-08-Liste | Als HA-Auswahl schreibbar; Register 490, WARNUNG; kein Live-Schreibtest |
| HP094/095, Beginn/Ende Leisemodus | Display zeigt Stunden 00–23 und Minuten in Zehn-Minuten-Schritten | Als HA-Uhrzeit-Auswahl schreibbar; Register 491/492, 0–143 in Zehn-Minuten-Schritten. Lokale Busrohwerte entsprachen 22:00/06:00 am Display; kein Live-Schreibtest. |
| HP047/048, Verzögerung bei Außen-Temperaturgrenzen | 0–60 min | Lesend |
| HP049/050, Außen-Temperaturgrenzen | −30–0 °C / −30–20 °C | Lesend |
| HP087, Pufferspeicher-Hysterese | 0–30 °C | Lesend |
| HP011, Warnschwelle für zu geringen Durchfluss | 0–95 l/min | Lesend; Schutzparameter |
| PP015, Nachlaufzeit der Heizkreispumpe | 0–99 min; 99 bedeutet Dauerbetrieb | HMI-Bereich belegt; HA-Registerzuordnung nicht verifiziert |
| PP016/018, Pumpendrehzahl max./min. | jeweils 20–100 % | Lesend |
| AP073, Sommer-/Winter-Umschaltung | 10–30,5 °C; 30,5 °C deaktiviert die automatische Umschaltung | HMI-Bereich belegt; HA-Registerzuordnung nicht verifiziert |
| AP075, Neutralband für Sommer/Winter | 0–20 °C | HMI-Bereich belegt; HA-Registerzuordnung nicht verifiziert |
| AP080, Frostschutz-Außentemperatur | −30–30,5 °C | HMI-Bereich belegt; Schutzparameter, HA-Registerzuordnung nicht verifiziert |

## Nur in verwandten Unterlagen beziffert

Die [Brötje-Anleitung BLW Split-K 6–16 C, 7682766 v07](https://polo.broetje.de/pdf/7682766.pdf) nennt DP070 40–65 °C, DP080 10–60 °C, DP160 60–75 °C und DP337 10–60 °C. Diese Werte wurden als enge HA-Schutzbereiche für die bereits freigegebenen TWW-Sollwerte verwendet; die Modellanleitung für BLW Split C beziffert sie nicht selbst. Dieselbe Split-K-Anleitung nennt auch die Bereiche für HP031, HP054 und HP062–068, die **inzwischen durch die Displayvideos der konkreten Anlage bestätigt** sind. Für HP094/095 nennt sie 0–143 als Zeitraster; die Busrohwerte stimmen lokal mit dem angezeigten Zehn-Minuten-Raster überein. Das bestätigt die Dekodierung stichprobenartig, aber keinen physischen Schreibvorgang. CP200 wird in anderen Brötje-Anleitungen mit 5–30 °C angegeben; auch das bleibt für BLW Split C ein konservativer HA-Schutzbereich, keine nachgewiesene HMI-Grenze.

Die BLW-Split-C-Anleitung selbst nennt für HP031 nur den Werkswert 4 min, für HP054 den Funktionszweck und für HP062–064 Cent als Preiseinheit sowie Werkswerte. Sie nennt dort **keine** Einstellgrenzen. Die neuen Displayvideos vom 12. Dezember 2026 zeigen die oben genannten Grenzen direkt in den Eingabemasken. Die GTW-08-Registerliste belegt Speicherformat und R/W-Kennzeichnung, aber keine sichere Schreibwirkung. Die Heizkennlinien-Grafik für CIRCB zeigt die eingestellte Steilheit und Basisstellung, jedoch **keine** Eingabemaske mit ihren Grenzwerten.

**Nicht als geklärt behandeln:** Heizkurven-Steigung und -Fußpunkte, GTW-08-Zuordnung für HP031, führende Hybrid-Registerbank und Live-Schreibwirkung, Sicherheit/Sperrparameter sowie mögliche Firmware-Abweichungen. Auch bei HP058/094/095 ist die physische Schreibwirkung noch nicht an dieser Anlage getestet. Die frühere BLW-Mono-Tabelle ist keine Modellquelle für diese Anlage. Neuere Brötje-Anleitungen weichen teils deutlich ab; ihre Werte dürfen nicht ungeprüft auf BLW Split C übertragen werden.

## Noch nicht als HA-Schreibregler freigegebene R/W-Gruppen

Diese Werte bekommen in HA eine Erklärung und eine **WARNUNG** im Sensorattribut,
aber keinen Schreibknopf. Die Gründe sind konkret und nicht durch einen
pauschalen Warnhinweis auf einem ungeprüften Schreibfeld zu ersetzen:

| Parametergruppe | Offener Nachweis vor Schreibfreigabe |
|---|---|
| Komfort-Sollwerte 1–5, Ferien- und temporärer Raum-Sollwert | Modellbezogene HMI-Grenzen, Schrittweiten und Zuordnung der Aktivitäten. |
| Heizkurven-Steigung und -Fußpunkte | Eingabemasken mit Modell- und kreisspezifischen Grenzen fehlen; die Grafik zeigt nur die aktuelle Einstellung. |
| Ferienbeginn/-ende und Wochenprogramme | Verifizierte mehrteilige Zeitkodierung, vollständiger Schreib- und Rückleseablauf. |
| Maximale Warmwassertemperatur DP046, Lade-Offsets und weitere Hysteresen | Eindeutige Registerzuordnung und getrennte Grenzen für jeden Parameter. |
| Legionellenschutz-Sollwert | Gerätespezifische Schutzgrenzen und sichere Einbindung in das Hygieneprogramm. |
| Hybridmodus, Preise, CO₂-Faktoren, Wirkungsgrad und COP-Schwelle | Führende Registerbank, Skalierung, gültige Werte und Verhalten des Zusatzerzeugers. |
| Frostschutz, Sommer-/Winter-Schwelle, Sperreingänge und Art des Zusatzerzeugers | Schutz- und Installationsabhängigkeiten einschließlich Verdrahtung. |
| Mischerwerte und Pumpengrenzen | Konkrete Grenzen und Baugruppen-Zuordnung. HP058/094/095 sind separat als HA-Auswahl freigegeben. |

Ein lesbarer Registerwert – auch aus einem älteren privaten Busmitschnitt –
beweist keine sichere Schreibwirkung. Es wurde an der realen Heizung nichts
geschrieben.
