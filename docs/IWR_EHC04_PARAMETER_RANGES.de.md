# Dokumentierte Parameterbereiche für BLW Split 6–16 C (EHC-04)

**Modellquelle:** [Brötje, Installations- und Wartungsanleitung BLW Split 6–16 C, 7685648 v08](https://polo.broetje.de/pdf/not-7685648-08.pdf). Das Titelblatt nennt BLWSI1116OHC; die technische Tabelle ordnet diesem Innenmodul auch AWHP 11 TR-2 zu. Die beiden Modellbezeichnungen sind auf den bereitgestellten Typenschildern erkennbar. Keine Seriennummer oder andere individuelle Typenschilddaten gehören in dieses Dokument. Das genaue Firmware-Release und viele HMI-Schrittweiten sind nicht belegt. Vor zusätzlichen HA-Schreibfreigaben bleiben Registerbank, Skalierung und Abhängigkeiten zu prüfen.

## Direkt in der Anleitung für BLW Split C beziffert

| Parameter | Dokumentierter Bereich | Status in HA |
|---|---|---|
| CP000, maximaler Vorlauf CIRCA | 7–90 °C für Heizkreis A; angegebene Werkseinstellung bei hydraulischem Zusatzerzeuger 75 °C | Lesend |
| CP070, Nacht-Sollwert | 5–30 °C | Lesend |
| CP240, Raumfühlereinfluss | 0–10 | Lesend |
| DP046, maximale TWW-Temperatur | 10–70 °C | Lesend |
| DP047, maximale TWW-Dauer | 1–10 h | Lesend |
| DP048, Mindest-Heizdauer vor TWW | 0–10 h | Lesend |
| DP120, TWW-Hysterese | 0–40 °C | Lesend |
| HP000, Bivalenztemperatur | −10–20 °C | In HA schreibbar: Register 487 (INT16, 0,01 °C), HA-Schrittweite 0,1 °C. Display-Schrittweite und Abgleich mit dem aktuellen Buswert sind noch offen; kein Live-Schreibtest. |
| HP030, Generator-Startverzögerung | 0 = Automatik oder 1–600 min | Lesend |
| HP047/048, Verzögerung bei Außen-Temperaturgrenzen | 0–60 min | Lesend |
| HP049/050, Außen-Temperaturgrenzen | −30–0 °C / −30–20 °C | Lesend |
| HP087, Pufferspeicher-Hysterese | 0–30 °C | Lesend |
| HP011, Warnschwelle für zu geringen Durchfluss | 0–95 l/min | Lesend; Schutzparameter |
| PP016/018, Pumpendrehzahl max./min. | jeweils 20–100 % | Lesend |

## Nur in verwandten Unterlagen beziffert

Die [Brötje-Anleitung BLW Split-K 6–16 C, 7682766 v07](https://polo.broetje.de/pdf/7682766.pdf) nennt DP070 40–65 °C, DP080 10–60 °C, DP160 60–75 °C und DP337 10–60 °C. Diese Werte wurden als enge HA-Schutzbereiche für die bereits freigegebenen TWW-Sollwerte verwendet; die Modellanleitung für BLW Split C beziffert sie nicht selbst. CP200 wird in anderen Brötje-Anleitungen mit 5–30 °C angegeben; auch das bleibt für BLW Split C ein konservativer HA-Schutzbereich, keine nachgewiesene HMI-Grenze.

**Nicht als geklärt behandeln:** maximale Vorlauftemperatur von CIRCB (nicht gesondert beziffert), HP031, HP054, Hybrid-Kosten/-CO₂-Koeffizienten, zeitliche Kodierung der Leisemodus-Uhrzeiten HP094/095, Schrittweiten, Sicherheits-/Sperrparameter und mögliche Firmware-Abweichungen. Die frühere BLW-Mono-Tabelle ist keine Modellquelle für diese Anlage. Neuere Brötje-Anleitungen weichen teils deutlich ab; ihre Werte dürfen nicht ungeprüft auf BLW Split C übertragen werden.
