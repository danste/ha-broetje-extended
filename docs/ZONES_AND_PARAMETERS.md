# Zonen und neue Diagnoseparameter

## Was ist eine Zone?

Eine **Zone** ist ein separat geregelter Kreis der Heizungsanlage. Das kann ein
Heizkreis, ein Heiz-/Kühlkreis oder ein Warmwasserkreis sein. Sie ist **nicht**
automatisch ein einzelnes Zimmer. Jede Zone hat eine eigene Registerbank;
gleichartige Parameter liegen bei der IWR/GTW-08 jeweils 512 Adressen auseinander.
Die Integration legt Entitäten nur für die in Home Assistant konfigurierten
Zonennummern an. Ein angezeigter Sentinel-Wert ist kein nutzbarer Parameter.

## Neue rein lesende Diagnose-Sensoren

Die Namen sind in Home Assistant übersetzt. Zusätzlich erklärt das
Zustandsattribut `beschreibung` die Bedeutung; `register_address` zeigt die
Quelle. Auch wichtige bereits vorhandene Zonenparameter wie Heizkurven,
Warmwasser-Sollwerte, Ferien-Sollwerte und die gewählte Betriebsart erhalten
jetzt eine kurze Erklärung. Die neuen Diagnose-Entitäten sind **keine
Bedienelemente**.

| Bereich | Parameter | Bedeutung |
|---|---|---|
| Warmwasser | Mindest-Heizzeit vor Warmwasser | Mindestdauer des Heizbetriebs vor einer Warmwasserbereitung, in Stunden. |
| Warmwasser | Maximale Warmwasserbereitungszeit | Obergrenze für einen Warmwasser-Bereitungszyklus, in Stunden. |
| Zusatzerzeuger | Art des Zusatzerzeugers | Keiner, einstufige/zweistufige Elektroheizung oder Heizkessel. |
| Zusatzerzeuger | Bivalenztemperatur HP000 | Die GTW-08-Herstellerliste ordnet Register 487 ausdrücklich HP000 zu. Oberhalb dieser Außentemperatur bleibt der Zusatzerzeuger im normalen Heizbetrieb gesperrt. In HA als Zahlenregler von −10 bis +20 °C verfügbar; aktuelle Display-Anzeige und Buswert sind noch abzugleichen. Kein Live-Schreibtest. |
| Zusatzerzeuger | Startverzögerung | Wartezeit bis zur nächsten Zusatzstufe, in Minuten. |
| Hybridregelung | Hybridmodus | Auswahlstrategie: aus, Kosten, Primärenergie oder CO₂. |
| Hybridregelung | Strompreis Hoch-/Niedertarif | Hinterlegte Tarifwerte. Die BLW-Split-C-Anleitung nennt Cent; die Buswerte bleiben bis zum Displayabgleich Rohwerte ohne Währungseinheit. |
| Hybridregelung | Gas- oder Ölpreis | Hinterlegter Brennstoffpreis in Cent je m³ oder Liter laut BLW-Split-C-Anleitung; Buswert bis zum Displayabgleich ohne Währungseinheit. |
| Hybridregelung | CO₂-Faktoren | Hinterlegte Faktoren für Strom beim Heizen, Strom bei Warmwasserbereitung und Gas/Öl; ohne gesicherte Einheit als Rohwerte angezeigt. |
| Hybridregelung | HP068 Wirkungsgrad | Am Display einstellbarer Prozentwert. Die BLW-Split-C-Anleitung erwähnt ihn nicht in der Hybridstrategie-Tabelle. Die verwandte Split-K-Anleitung nennt „Kesselwirkungsgrad im Hybridsystem“, die Split-P-Anleitung „Nicht verwendet“. Wirkung an dieser Anlage ungeklärt; Hybrid-Bank lesbar, Gerätebank standardmäßig deaktiviert. |
| Hybridregelung | COP-Grenze Primärenergie | Mindest-COP für die Freigabe der Wärmepumpe bei der Strategie „Primärenergie“. |

Die Hybridparameter existieren laut GTW-08-Tabellenblättern in einer
**Gerätebank** (464–472) und einer **Hybrid-Bank** (9221–9229).
Die möglicherweise gespiegelte Gerätebank ist standardmäßig deaktiviert;
der interne Schlüssel `_backup` bleibt für stabile HA-Entitäts-IDs bestehen,
bezeichnet aber keine nachgewiesene Zusatzerzeuger-Regelung. Identische Werte
beweisen nicht, welche Bank Änderungen steuert. Präzise
Preisregister werden derzeit nicht als Entitäten angeboten, wenn die Anlage
dafür nur „kein Wert“ liefert. Ebenso bedeutet eine lesbare Registerantwort
keine Freigabe zum Schreiben.

## Weitere Diagnosesensoren

Weitere dokumentierte, privat als lesbar klassifizierte Skalare und Datenblöcke werden als reine Diagnosesensoren dargestellt. Deutsche Namen und das Attribut `beschreibung` erklären ihre Bedeutung; unklare Maßeinheiten und Bitkodierungen bleiben Rohwerte. Sicherheitskritische Zusatzsensoren tragen `⚠`, regelungsrelevante `⚙`; beide sind zunächst deaktiviert. Das Attribut `parameterklasse` unterscheidet „nur lesen“ von bereits vorhandenen Bedienelementen. Bestehende Bedienelemente bleiben funktional unverändert; der Legionellenschutz-Sollwert ist als sicherheitskritisch markiert. Sentinel-Werte erscheinen weiterhin als „Nicht verfügbar“.

## Ferienzeiten und Tagesprogramme

- **Ferienbeginn und Ferienende** sowie das Ende einer temporären Betriebsart
  werden je Zone aus dem sechs Byte langen CiA-301-Zeitformat gelesen. Angezeigt
  wird die **lokale Gerätezeit ohne Zeitzonenbehauptung**; leere/ungültige
  Werte erscheinen als nicht verfügbar. Ob ein Ferienzeitraum gerade aktiv ist,
  ergibt sich daraus allein noch nicht. Ein nichtleerer Wert muss noch mit dem
  Gerätedisplay abgeglichen werden.
- **Tagesprogramme** enthalten bis zu sechs Umschaltungen in Zehn-Minuten-
  Schritten. Die Sensoren zeigen Uhrzeit und zugehörige Aktivität/Sollwertart.
  Unbekannte Kennungen werden als Hex-Code angezeigt, nicht geraten. Das
  dokumentierte Leermuster bleibt nicht verfügbar. Programm 1–3 sind
  Heizprogramme, Programm 4 das Kühlprogramm; Wochentag 1 ist Montag.
- Die Tagesprogramm-Sensoren sind **standardmäßig deaktiviert**. Werden alle
  aktiviert, sind pro Zone 28 zusätzliche Zehn-Register-Blöcke je Pollingrunde
  nötig. Eine kompakte Wochenansicht mit sparsamem Polling ist noch offen.

Grundlagen: [Remeha GTW-08-Parameterliste, CiA-301-Zeitformat](https://tools.remeha.nl/wp-content/uploads/sites/11/2020/10/NOT-7740789-01-GTW08-Parameterlijst.pdf#page=10)
und die [Dokumentation einer unabhängigen GTW-08-Zeitprogramm-Implementierung](https://aio-remeha-modbus.readthedocs.io/en/latest/api/aio_remeha_modbus.gtw08.time_program.html).
Die Dekoder wurden unabhängig für dieses Projekt implementiert; die produktive
Home-Assistant-Installation wurde nicht verändert. Heizkurvenwerte sind bereits
als Lesesensoren vorhanden. Sichere Bedienelemente gehören in eine später
separat freizugebende Schreibphase.
