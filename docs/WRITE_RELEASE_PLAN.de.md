# Nachweise vor weiteren HA-Schreibfreigaben

Dieses Dokument trennt **am Display einstellbar**, **über GTW-08 lesbar** und
**über GTW-08 nachweisbar schreibbar**. Eine R/W-Markierung in der Herstellerliste
oder ein erfolgreicher Lesezugriff belegt die tatsächliche Modbus-Schreibwirkung
noch nicht. Der Branch führt keine Schreibtests an der laufenden
Heizung durch; die Projektregel in [`AGENTS.md`](../AGENTS.md) verbietet das in
dieser Phase.

## Stand und konkrete Freigabekriterien

| Parameter | Bereits belegt | Fehlender Nachweis vor einem HA-Schreibknopf |
|---|---|---|
| HP031, Abschaltverzögerung | Am Display 0–600 min; modellgenaue Anleitung nennt den Werkswert. | Keine HP031-Adresse in der gebündelten GTW-08-XLSX, der deutschen Parameterliste oder der 2023er GTW-08-Anleitung. Ohne dokumentierte oder eindeutig korrelierte Adresse keine Freigabe. |
| HP054, COP-Grenze | Display 1,0–5,0, Schritt 0,1; Hersteller nennt 472 und 9229, beide R/W. | Welche Bank eine Änderung am Display führt und welche Modbus-Schreibzugriffe wirksam sind. Nur relevant für primärenergiegeführte Optimierung. |
| HP061, Hybridstrategie | Hersteller nennt 464 und 9221, je 0–3 und R/W. | Gleicher Bank- und Wirkungsnachweis; Änderung kann die Auswahl von Wärmepumpe und Zusatzerzeuger verändern. |
| HP062–064, Energiepreise | Display je 1–250, Schritt 1; grobe Werte in 465–467 und 9222–9224, R/W. | Bankabgleich vor/nach einer einzelnen Displayänderung und danach gezielter Modbus-Schreib-/Rücklesetest. Präzise Preisregister sind nicht als Fallback anzunehmen. |
| HP065–067, CO₂-Faktoren | Display je 0–100, Schritt 1; Hersteller nennt 468–470 und 9225–9227, R/W. | Bankabgleich und kontrollierter Schreibtest; physikalische Einheit ist nicht eindeutig belegt. |
| HP068, Wirkungsgrad | Display 50–150 %; Hersteller nennt 471 und 9228, R/W. | Zusätzlich zur Bankfrage ist die Regelwirkung für BLW Split C offen: verwandte Brötje-Anleitungen widersprechen sich. Bis dahin kein Schreibknopf. |
| CP230/CP210/CP220, Heizkurve | Zonenregister für Steigung, Tages- und Nachtfußpunkt sind lesbar; die Herstellerliste nennt R/W. | Eingabemasken mit Min/Max/Schritt je aktivem Kreis und Abgleich mit den Bus-Rohwerten. Nur aktive Heizkreise zulassen und Vorlaufgrenze beachten. |
| Ferienbeginn/-ende und Wochenprogramm | Dreiregistrige Gerätezeiten bzw. zehnregistrige Tagesblöcke sind lesend dekodiert. | Nichtleere Werte mit dem Display abgleichen; Kodierung, vollständiger mehrteiliger Schreib-/Rückleseablauf, Aktivierung und Rücksetzung als Einheit prüfen. |

Die [modellgenaue BLW-Split-C-Anleitung](https://polo.broetje.de/pdf/not-7685648-08.pdf#page=71)
beschreibt die Hybridstrategien und ihre Parameter. Die beigefügte
[GTW-08-Registertabelle](../GTW-08-Modbus-parameterlijst.xlsx) belegt Register,
Typen und R/W-Markierung.
Grenzen aus anderen Baureihen werden nicht als Grenzen dieser Anlage ausgegeben.

## Nächster Messschritt: Bankvergleich ohne Modbus-Schreiben

Für **einen** gut rücksetzbaren Parameter, zum Beispiel HP062, werden zwei
frische *lesende* Mitschnitte benötigt: unmittelbar vor und nach einer kleinen
Änderung **am Heizungsdisplay**. Vor jedem Mitschnitt muss geklärt sein, dass
der zusätzliche Gateway-Zugriff HA nicht stört; nach einer zweiten
Verbindungsablehnung keine weiteren Direktproben. Bestehende Mitschnitte vom
9. Dezember sind dafür nicht zeitgleich mit den Displayvideos und können
die Bankfrage nicht entscheiden. Rohdaten und Verbindungsdaten bleiben unter
git-ignoriertem `diagnostics/`.

```text
python tools/readonly_modbus_probe.py --catalog code --match hybrid_electricity_high_tariff --max-probes 2
python tools/readonly_modbus_probe.py --execute --host <Gateway> --unit-id <Unit-ID> --catalog code --match hybrid_electricity_high_tariff --max-probes 2 --output diagnostics/hybrid-vorher.json
# Nach der Änderung am Display denselben Leseaufruf mit --output diagnostics/hybrid-nachher.json wiederholen.
python tools/compare_hybrid_bank_captures.py --before diagnostics/hybrid-vorher.json --after diagnostics/hybrid-nachher.json --parameter HP062 --before-display <alter-Wert> --after-display <neuer-Wert> --output diagnostics/hybrid-vergleich.json
```

Der erste Befehl zeigt **nur einen Leseplan**. Der zweite Befehl und seine
Wiederholung erzeugen **ausschließlich Lese-Mitschnitte**. Sie
erfordern einen abgestimmten Wartungsablauf mit nur einem Gateway-Client;
dieses Dokument startet ihn nicht. Der letzte Befehl vergleicht vorhandene
private Mitschnitte offline. Folgen **beide** Bänke der Displayänderung,
bleibt die Schreibautorität mehrdeutig. Folgt nur eine, ist sie ein Kandidat,
aber ein Modbus-Schreibvorgang ist noch immer nicht bewiesen. Anschließend
den Ausgangswert am Display wiederherstellen und erneut lesend prüfen.

## Späterer kontrollierter Schreibtest und Rücksetzung

Erst nach eindeutiger Bankzuordnung, vollständigen Grenzen/Abhängigkeiten und
einem für diese Anlage vereinbarten Wartungsfenster: aktuellen HMI- und
Buswert festhalten; einen kleinen, innerhalb des HMI-Bereichs liegenden Wert
über den **begrenzten HA-Koordinator** schreiben; an derselben Bank und am
Display rücklesen; den Ausgangswert über denselben begrenzten Pfad
wiederherstellen und erneut prüfen. Bei Abweichung keine weiteren Parameter
testen und am Gerät den ursprünglichen Wert prüfen. Der rohe Debug-Schreibdienst
ist dafür kein Ersatz. Erst danach wird der einzelne Parameter in die
HA-Schreib-Allowlist aufgenommen und mit Grenz-, Schritt-, Verfügbarkeits-,
Bank- und Rücklesetests committed.
