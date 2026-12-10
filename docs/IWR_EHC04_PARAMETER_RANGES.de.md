# Dokumentierte Parameterbereiche der EHC-04-Reglergeneration

Quelle: [Brötje, BLW Mono 6–11, Installations-, Bedienungs- und Wartungsanleitung, 7756124 v06](https://polo.broetje.de/pdf/not-7756124-06.pdf), insbesondere Parameterlisten auf den Druckseiten 68–72. Das ist eine **Modellkandidaten-Quelle**, keine Bestätigung der Grenzen jedes konkreten Geräts. EHC-04/SCB-04 B allein unterscheiden BLW Mono und BLW Split nicht eindeutig. Vor einer zusätzlichen HA-Schreibfreigabe sind Modell, Firmware, Registerbank, Skalierung und Abhängigkeiten zu prüfen. Die Anleitung nennt für viele Werte keine Schrittweite.

| Parameter | Dokumentierter Bereich | Status in HA |
|---|---|---|
| CP200, manueller Raum-Sollwert | 5–30 °C (in weiteren Brötje-Anleitungen dieser Parameterfamilie) | Bedienelement; 0,5-°C-Schritt nicht durch Modellanleitung bestätigt |
| CP000, maximaler Vorlauf CIRCA | 7–90 °C für Heizkreis A; hydraulische Konfiguration kann enger sein | Lesend |
| CP070, Nacht-Sollwert | 5–30 °C | Lesend |
| CP240, Raumfühlereinfluss | 0–10 | Lesend |
| DP046, maximale TWW-Temperatur | 10–70 °C | Lesend |
| DP047, maximale TWW-Dauer | 1–10 h | Lesend |
| DP048, Mindest-Heizdauer vor TWW | 0–10 h | Lesend |
| DP070, TWW-Komfort | 40–65 °C | Bedienelement; Schutzbereich angeglichen |
| DP080, TWW-Reduziert | 10–60 °C | Bedienelement; Schutzbereich angeglichen |
| DP120, TWW-Hysterese | 0–40 °C | Lesend |
| DP160, Anti-Legionellen-Sollwert | 60–75 °C | Lesend; sicherheitsrelevant |
| DP337, TWW-Ferien | 10–60 °C | Bedienelement; Schutzbereich angeglichen |
| HP000, Bivalenztemperatur | −10–20 °C | Lesend |
| HP030/031, Generator-Start/-Stoppverzögerung | 0–600 min | Lesend |
| HP047/048, Verzögerung bei Außen-Temperaturgrenzen | 0–60 min | Lesend |
| HP049/050, Außen-Temperaturgrenzen | −30–0 °C / −30–20 °C | Lesend |
| HP054, COP-Grenzwert | 1–5 | Lesend |
| HP062/063/064, Hybrid-Kosten | jeweils 1–250 in der Display-Skalierung der Anleitung | Lesend; Registerbank/Einheit ungeklärt |
| HP065/066/067, Hybrid-CO₂-Koeffizienten | jeweils 0–100 | Lesend |
| HP068, Gerätewirkungsgrad | 50–150 % | Lesend |
| HP087, Pufferspeicher-Hysterese | 0–30 °C | Lesend |
| PP016/018, Pumpendrehzahl max./min. | jeweils 20–100 % | Lesend |

**Nicht als geklärt behandeln:** maximale Vorlauftemperatur von CIRCB (nicht gesondert beziffert), zeitliche Kodierung der Leisemodus-Uhrzeiten HP094/095, Schrittweiten, Sicherheits-/Sperrparameter und mögliche modell- oder firmwareabhängige Grenzen. Neuere Brötje-Anleitungen weichen teils deutlich ab (beispielsweise DP046 bis 75 °C und Hybrid-Kosten bis 655,35); ihre Werte dürfen nicht ungeprüft auf EHC-04 übertragen werden.
