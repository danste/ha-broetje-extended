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
| Zusatzerzeuger | Sperrtemperatur | Oberhalb dieser Außentemperatur ist der Zusatzerzeuger im normalen Heizbetrieb gesperrt. Das ist keine universelle Bivalenztemperatur. |
| Zusatzerzeuger | Startverzögerung | Wartezeit bis zur nächsten Zusatzstufe, in Minuten. |
| Hybridregelung | Hybridmodus | Auswahlstrategie: aus, Kosten, Primärenergie oder CO₂. |
| Hybridregelung | Strompreis Hoch-/Niedertarif | Hinterlegte Tarifwerte. Die Herstellerliste nennt keine eindeutige Währungseinheit; deshalb werden sie als Rohwerte ohne Währung angezeigt. |
| Hybridregelung | Gas- oder Ölpreis | Hinterlegter Brennstoffpreis, ebenfalls ohne gesicherte Währungseinheit. |
| Hybridregelung | CO₂-Faktoren | Hinterlegte Faktoren für Strom beim Heizen, Strom bei Warmwasserbereitung und Gas/Öl; ohne gesicherte Einheit als Rohwerte angezeigt. |
| Hybridregelung | Kesselwirkungsgrad | In der Regelung verwendeter Wert, mit Herstellerfaktor 0,01 skaliert. |
| Hybridregelung | COP-Grenze Primärenergie | Mindest-COP für die Freigabe der Wärmepumpe bei der Strategie „Primärenergie“. |

Die Hybridparameter existieren in einer **Gerätebank** und einer
**Zusatzerzeugerbank**. Beide werden getrennt angezeigt; identische Namen
beweisen nicht, welche Bank die Regelentscheidung steuert. Präzise
Preisregister werden derzeit nicht als Entitäten angeboten, wenn die Anlage
dafür nur „kein Wert“ liefert. Ebenso bedeutet eine lesbare Registerantwort
keine Freigabe zum Schreiben.

## Noch ausstehend

Ferien-Zeitstempel und Tagesprogramme sind als Datenblöcke lesbar, aber ihr
Zeit-/Byteformat ist noch nicht ausreichend validiert. Eine falsch dekodierte
Ferienzeit oder Schaltzeit wäre irreführend. Heizkurvenwerte sind bereits als
Lesesensoren vorhanden; sichere Bedienelemente gehören in eine später separat
freizugebende Schreibphase.
