# HA-Parameteransicht mit dauerhaft sichtbaren Erklärungen

## Übersichtliche Einrichtung und Zonennamen

Die automatische Zonenerkennung zeigt nur Zonen mit gültigem Typ und
eingeschalteter Funktion (Heizkreis, Heiz-/Kühlkreis, Warmwasser,
Prozesswärme oder Schwimmbad). Eine
fehlgeschlagene Registerabfrage ist **keine** zusätzliche „unknown“-Zone.
Bei einer frischen Einrichtung werden pro aktivem Kreis nur zum Typ passende
und beim ersten Abruf lesbare Entitäten angelegt; nicht passende oder
unbekannte Werte werden nicht als 98 identische Entitäten je Kreis gezeigt.
Ein vorübergehender Lesefehler kann einen Wert beim ersten Start auslassen;
nach Wiederherstellung der Verbindung lässt er sich durch Neuladen der
Integration erneut erkennen.

Nach der Zonenauswahl kann jeder Kreis einen **lokalen Namen** erhalten,
zum Beispiel „Erdgeschoss“. Die funktionale Bezeichnung bleibt daneben
sichtbar, etwa „Zone 1 – Erdgeschoss (direkter Heizkreis)“. Individuelle Namen
werden nur in der lokalen HA-Konfiguration gespeichert, nicht im Quellcode.
Sie lassen sich später unter den Integrationsoptionen → **Zonen benennen**
ändern. Die *manuelle* Zonenauswahl bleibt für Sonderfälle verfügbar und
zeigt weiterhin alle 12 technisch möglichen Zonen.

Das Modell BLWSI1116OHC/AWHP 11 TR-2 ist nicht als allgemeiner Gerätename
fest eingebaut, weil dieselbe Integration andere IWR/GTW-08-Anlagen bedienen
kann. Die Zuordnung und Grenzen der für dieses Modell belegten Parameter
stehen in [IWR_EHC04_PARAMETER_RANGES.de.md](./IWR_EHC04_PARAMETER_RANGES.de.md).

**Stand der Grenzwertprüfung:** Die modellgenaue BLW-Split-C-Anleitung
bestätigt zusätzlich Bereiche für die TWW-Zusatzerzeuger-Verzögerungen
(DP090/100: 0–120 min, DP110: 0–255 min), den TWW-Pumpennachlauf
(DP213: 0–99 min), den Heizpumpennachlauf (PP015: 0–99 min) sowie
Sommer-/Winter- und Frostschutzschwellen (AP073: 10–30,5 °C,
AP075: 0–20 °C, AP080: −30–30,5 °C). Ihre HA-Registerzuordnung ist noch
nicht verifiziert; eine HMI-Grenze allein ist keine geprüfte
Modbus-Schreibfreigabe. Neue Videos vom 12. Dezember 2026 zeigen die
Eingabegrenzen am konkreten Gerät: CIRCB-Vorlauf 7–95 °C, HP031
0–600 min, HP054 1,0–5,0, HP062–064 je 1–250, HP065–067 je 0–100
und HP068 50–150 %. Der CIRCB-Vorlauf ist nun auch in HA mit
kreistypabhängiger Obergrenze schreibbar. Für HP031 fehlt die eindeutige
GTW-08-Registerzuordnung; Hybridwerte bleiben wegen ungeklärter führender
Registerbank und Schreibwirkung lesend. Bei HP068 widersprechen sich
verwandte Modellanleitungen („Kesselwirkungsgrad im Hybridsystem“ versus
„Nicht verwendet“); die modellgenaue Anleitung nennt ihn nicht in der
Hybridstrategie-Tabelle. Daher bleibt HP068 in der Hybrid-Bank lesbar, aber
nicht schreibbar; eine Regelwirkung ist nicht belegt. Die Leisemodus-Uhrzeiten zeigen
zehnminütige HMI-Schritte und sind jetzt als Uhrzeit-Auswahl in HA schreibbar;
auch die Leisemodus-Stufe HP058 ist als Auswahl verfügbar. Ein physischer
Schreibtest an der laufenden Anlage wurde nicht durchgeführt.
Die Heizkennlinien-Grafik zeigt nur aktuelle Werte und keine
Eingabegrenzen für Steigung oder Fußpunkte.
Der genaue Nachweis- und Freigabeweg für diese und weitere offene Werte steht
in [WRITE_RELEASE_PLAN.de.md](./WRITE_RELEASE_PLAN.de.md).

Die normale Home-Assistant-Entitätenkarte zeigt das Attribut `beschreibung`
nicht dauerhaft. Diese Integration liefert deshalb die optionale Karte
`broetje-parameter-card.js`. Sie zeigt Name, aktuellen Wert und Erklärung in
einer Zeile; „Einstellung öffnen“ öffnet für Zahlen und Auswahlen die normale
HA-Bedienoberfläche. Ohne diese Dashboard-Karte bleiben die Erklärungen in den
Entitätsdetails abrufbar, aber nicht ständig sichtbar.

Nach Installation von Version 0.4.22b4 und HA-Neustart unter **Einstellungen →
Dashboards → Ressourcen** die JavaScript-Ressource
`/local/broetje_heatpump/broetje-parameter-card.js?v=0.4.22b4` als
**JavaScript-Modul** ergänzen. Dann eine manuelle Dashboard-Karte anlegen:

```yaml
type: custom:broetje-parameter-card
title: Brötje – Parameter und Signale
```

Ohne `entities` zeigt die Karte automatisch alle geladenen Brötje-Zahlen,
Auswahlen und Sensoren mit einem `beschreibung`-Attribut – also auch die neu
hinzugefügten Bedienelemente. Wer nur eine Auswahl sehen möchte, kann später
eine explizite `entities`-Liste ergänzen. Für Werte ohne Beschreibung zeigt
die Karte ausdrücklich „Keine Beschreibung hinterlegt“.

## Schreibfreigabe dieses Entwicklungsstands

Nur folgende IWR-Register sind als Standard-Bedienelemente freigegeben:

| Funktion | Register | Prüfung |
|---|---|---|
| Manuelle Raumtemperatur | 664 + 512 je Zone | Nur Heiz-/Kühlzone, 5–30 °C, 0,5 °C |
| Zonen-Betriebsart | 649 + 512 je Zone | Nur aktiver Kreis, dokumentierte Werte 0–2 |
| Gewähltes Zeitprogramm | 688 + 512 je Zone | Nur aktiver Kreis, Programm 1–3; Schaltzeiten bleiben unverändert |
| TWW Komfort | 665 + 512 je Zone | Nur Warmwasserzone, 40–65 °C, 0,5 °C |
| TWW Reduziert / Ferien | 666–667 + 512 je Zone | Nur Warmwasserzone, 10–60 °C, 0,5 °C |
| TWW ECO / Komfort | 479 | Nur bei erkanntem Hybrid-Zusatzerzeuger, Werte 0/1 |
| TWW Mindest-Heizzeit / Höchstdauer | 477 / 478 | 0–10 h bzw. 1–10 h; ganze Stunden |
| Startverzögerung Zusatzstufe | 488 | 0 = Automatik oder 1–600 min |
| Nacht-Sollwert Heizkreis | 655 + 512 je Zone | Nur Heizkreise, 5–30 °C; HA-Schritt 0,1 °C |
| Maximaler Vorlauf Heizkreis A/B | 672 + 512 je Zone | Direkter Kreis 7–90 °C (HA-Schritt 0,1 °C); Mischerheizkreis 7–95 °C in ganzen Grad laut Display |
| Warmwasser-Hysterese | 680 + 512 je Zone | Nur Warmwasserzone, 0–40 °C; HA-Schritt 0,1 °C |
| Bivalenztemperatur HP000 | 487 | −10 bis +20 °C; HA-Schritt 0,1 °C |
| Heizen / Warmwasser freigeben | 500 / 501 | Aus/Ein; WARNUNG: Abschalten unterbricht die jeweilige Versorgung |
| Sommerbetrieb erzwingen | 389 | Aus/Ein; WARNUNG: Raumheizung wird unterdrückt |
| Regelstrategie Heizkreis | 671 + 512 je Zone | Automatisch, Raum-, Außen- oder kombinierte Regelung; nur Heizkreise |
| Leisemodus-Stufe und Uhrzeiten HP058/094/095 | 490–492 | Stufe Aus/1–5 und Uhrzeiten 00:00–23:50 in 10-Minuten-Schritten; WARNUNG, kein Live-Schreibtest |

Alle in HA geladenen IWR-Sensoren, Binärsensoren und Bedienelemente besitzen
ein Attribut `beschreibung`. Die Karte zeigt es dauerhaft direkt beim Wert.
Jedes Bedienelement trägt eine sichtbare **WARNUNG**, die die Karte farblich
hervorhebt. Wo eine technische Bedeutung nicht verifiziert ist, wird das
ausdrücklich gesagt. Ein R/W-Vermerk in der Herstellerliste allein schaltet
keinen weiteren Schreibregler frei.

**Wichtige Einordnung:** Die Typenschilder ordnen die Anlage der
[Brötje BLW Split 6–16 C](https://polo.broetje.de/pdf/not-7685648-08.pdf)
zu. Deren Anleitung beziffert die Grenzen von DP070/DP080/DP337 nicht; die
HA-Schutzbereiche 40–65 °C (Komfort) und 10–60 °C (Reduziert/Ferien) stammen
aus der [verwandten Brötje Split-K-Anleitung](https://polo.broetje.de/pdf/7682766.pdf).
Sie sind deshalb **nicht als Display-Grenzen der konkreten Anlage verifiziert**.
Gleiches gilt für die 0,5-°C-Schrittweite und den manuellen Raum-Sollwert
5–30 °C. Die Parameterkarte kennzeichnet das dauerhaft. Die Enum-Werte der
Betriebsarten und Zeitprogrammauswahl sind in der Registerliste beschrieben.

Vor jedem Schreiben wird der aktuelle Registerwert neu gelesen; bei
Zonenparametern zusätzlich der Zonentyp.
Der Schreibwert wird auf Grenzen, Schrittweite, Datenbreite und exakte
Skalierung geprüft. Nach dem Schreiben muss derselbe Rohwert zurückgelesen
werden; sonst meldet HA einen Fehler. Zwischen Änderungen liegen mindestens
fünf Sekunden. Der Debug-Schreibdienst bleibt gesperrt. **Es wurde kein
Schreibvorgang an der realen Heizung getestet.**

Die Videos zeigen weitere am Display bedienbare Installateurparameter, unter
anderem Heizkurve, Hybridpreise,
Pumpengrenzen, Sperreingänge, Legionellenschutz und Zeitprogramme. Diese sind
derzeit nicht als HA-Schreibbefehle freigegeben: Für sie fehlen teils genaue
HMI-Grenzen, Auswirkungen/Abhängigkeiten, eine geprüfte Bank-Zuordnung oder
ein sicheres mehrteiliges Schreibverfahren. Lesbare Werte bleiben Sensoren.
Die GTW-08-Herstellerliste identifiziert die bisher als „Sperrtemperatur des
Zusatzerzeugers“ bezeichnete Adresse 487 als **HP000, Bivalenztemperatur**.
Der HA-Zahlenregler erlaubt −10 bis +20 °C in 0,1-°C-Schritten; die
Display-Schrittweite ist noch nicht verifiziert. Das unskalierte 16-Bit-Wort
steht im Attribut `modbus_rohwert`, der Reglerwert ist mit 0,01 °C pro
Rohschritt skaliert. Der aktuelle Buswert muss noch mit dem Display abgeglichen
werden. Ein Live-Schreibtest wurde nicht durchgeführt.
Der vorhandene „Steuerungsmodus“ einer Zone bietet nur Zeitprogramm,
Manuell und Aus; er ist kein Ferienmodus.
Zeitprogramme und Ferien-Zeitstempel sind nur lesend; leere Blöcke bleiben
nicht verfügbar. Änderungen dieser Funktionen gehören in eine separat
geprüfte Ausbaustufe, nicht in eine pauschale Registerfreigabe.
