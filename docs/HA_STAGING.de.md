# Home-Assistant-Teststand und Vergleich

Dieser Entwicklungsbranch enthält jetzt eine **eng begrenzte IWR-Schreibfreigabe**
für alltägliche Sollwerte und Betriebsarten. Der rohe Debug-Schreibdienst wird
weiterhin nicht registriert; die entsprechende Methode bleibt gesperrt.
Installateur- und Schutzparameter sind nur lesend. An der realen Heizung wurde
kein Schreibtest durchgeführt. Vor produktivem Einsatz die Änderungen und die
[HA-Parameteransicht](HA_PARAMETER_CARD.de.md) prüfen.

## Ist ein paralleler Betrieb möglich?

Upstream und Fork verwenden dieselbe Home-Assistant-Domain
`broetje_heating`. In einer HA-Konfiguration lassen sie sich deshalb nicht als
zwei unabhängige Integrationen nebeneinander installieren: Die Dateien des
Forks ersetzen die Dateien derselben Domain. Ein zweiter Konfigurationseintrag
würde denselben Code benutzen. Ein umbenannter Fork mit eigener Domain hätte
zwar getrennte Entitäten, würde aber einen zweiten Modbus-TCP-Client starten.
Bei einem Gateway ohne nachgewiesene Mehrfachverbindung ist das kein
zuverlässiger Live-Vergleich. Für diese Anlage ist der sichere Weg ein
**Vorher-/Nachher-Vergleich mit demselben Konfigurationseintrag**.

## Lokal bauen und prüfen

Im Repository-Stammverzeichnis:

```text
python -m unittest discover -s tests -v
python tools/build_ha_package.py
```

Der zweite Befehl erzeugt `dist/broetje-heating-0.4.17b1.zip`. Im Archiv liegt
genau der Pfad `custom_components/broetje_heating/`. `dist/` und die privaten
`diagnostics/`-Dateien sind von Git ausgeschlossen; Busmitschnitte und
Verbindungsdaten werden nicht verpackt. Vor der Installation den ausgegebenen
SHA-256-Wert prüfen.

## Spätere Einbindung (hier noch nicht durchgeführt)

1. Ein Home-Assistant-Backup erstellen und den bisherigen Ordner
   `config/custom_components/broetje_heating/` separat sichern. Den alten
   Entitätsbestand festhalten. Das vorhandene rein lesende Werkzeug
   `tools/inspect_ha_entities.py` kann Registry-/Recorder-Status erfassen;
   Ausgaben bleiben ausschließlich unter `diagnostics/`.
2. Home Assistant für ein Wartungsfenster anhalten. Das ZIP ins HA-
   Konfigurationsverzeichnis entpacken, sodass der enthaltene Ordner
   `custom_components` den bisherigen Integrationsordner überlagert. **Keinen
   zweiten Brötje-Konfigurationseintrag anlegen.** HA neu starten. Der bestehende
   Eintrag und seine eindeutigen Entitätskennungen sollen erhalten bleiben.
3. Im Integrationsprotokoll nach Import-/Einrichtungsfehlern sehen, dann
   repräsentative Temperatur-, Warmwasser-, Hybrid- und Zonenwerte prüfen.
   Deaktivierte kritische Sensoren einzeln aktivieren, nicht alle Zeitprogramme
   zugleich. Schreibaktionen erst nach gesonderter Prüfung der neuen
   Bedienelemente im Test-/Wartungsfenster ausführen; kein automatischer Live-Test.
4. Neue oder nicht verfügbare Entitäten mit dem gesicherten Stand vergleichen.
   `Nicht verfügbar` kann Sentinel, inaktives Teilsystem oder Lesefehler bedeuten.
   Zwei private Snapshots lassen sich so vergleichen:

   ```text
   python tools/compare_ha_snapshots.py --before diagnostics/ha-before.json --after diagnostics/ha-after.json --output diagnostics/ha-staging-diff.csv
   ```

5. Für den Rückbau den gesicherten Integrationsordner wiederherstellen und HA
   neu starten. Den bestehenden Konfigurationseintrag und die Entitätsregistry
   nicht löschen.

Während des manuellen Tests keine automatische HACS-Aktualisierung der
Originalintegration ausführen, da sie die Vorschaudateien überschreiben kann.
Eine zweite HA-Testinstanz ist für Oberflächenvergleiche möglich, wenn sie
einen Modbus-Replay/Simulator oder nachweislich unabhängigen Gateway-Zugriff
verwendet.
