# Brötje-Integration für Home Assistant — anlagenbezogener Fork

🇬🇧 [English version](README.md)

[![HACS Custom Integration](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://www.hacs.xyz/)

> **Fork, nicht das Originalprojekt.** Dieses Repository basiert auf [Henry Wiecherts `ha-broetje`](https://github.com/henrywiechert/ha-broetje). Der ursprüngliche Code, seine Git-Historie und die MIT-Lizenz bleiben kenntlich. Dieser Fork wird vor allem für eine **Brötje BLW Split 6–16 C** mit **Innengerät BLWSI1116OHC, Außengerät AWHP 11 TR-2 und IWR/GTW-08-Modbus-Gateway** angepasst. Er ist keine offizielle Brötje-Integration.

## Kompatibilität und Prüfstand

| Gerät oder Schnittstelle | Stand dieses Forks |
| --- | --- |
| BLWSI1116OHC + AWHP 11 TR-2 über IWR/GTW-08 | Vorrangiges Entwicklungsziel. Display-Menüs, Herstellerdokumentation und rein lesende Registerbeobachtungen wurden abgeglichen. Der Eigentümer hat eine frühere Fork-Version in Home Assistant genutzt; diese Branch-Version und Live-Schreibvorgänge sind noch nicht validiert. |
| Andere Brötje-Anlagen mit IWR/GTW-08 | Registerdefinitionen und Einrichtungswege bleiben vorhanden. Verfügbarkeit, Grenzen und Verhalten wurden für andere Modelle in diesem Fork **nicht erneut geprüft**. Ein dokumentiertes Register allein belegt keine Unterstützung an einem anderen Gerät. |
| Anlagen mit ISR Plus | Der übernommene ISR-Codepfad bleibt erhalten. Die Modellliste des Originalautors wurde für diesen Fork nicht erneut getestet. |

Das Originalprojekt nennt weitere getestete Modelle; das sind **Angaben des Upstream-Projekts, keine Tests dieses Forks**. Dessen [README](https://github.com/henrywiechert/ha-broetje#readme) dokumentiert diese Historie. Maßgebliche Modellquelle für das Entwicklungsziel ist die [Installationsanleitung BLW Split 6–16 C](https://polo.broetje.de/pdf/not-7685648-08.pdf). Private Seriennummern, Netzwerkdaten und Raumaufteilungen werden nicht veröffentlicht.

## Was dieser Fork ändert

- Erkennt aktive IWR-Zonen anhand von Zonentyp **und** Funktion. Die automatische Einrichtung zeigt nur aktive Kreise; die manuelle Auswahl aller 12 technisch möglichen Zonen bleibt für Sonderfälle erhalten.
- Erlaubt eigene, lokale Namen je Zone während der Einrichtung oder später in den Integrationsoptionen. In Home Assistant bleibt zusätzlich die erkannte Funktion sichtbar, etwa direkter Heizkreis, Mischerkreis oder Warmwasserspeicher.
- Legt bei einer frischen IWR-Einrichtung nur zum Zonentyp passende, lesbare Entitäten an. Unbekannte Enum-Werte, beim ersten Abruf fehlende Werte und unpassende Registerfamilien werden ausgelassen. Nach einem vorübergehenden Lesefehler kann ein Neuladen der Integration nötig sein.
- Ergänzt rein lesende Diagnosewerte und verständliche Beschreibungen für alle angelegten IWR-Entitäten. Eine [optionale Dashboard-Karte](docs/HA_PARAMETER_CARD.de.md) zeigt Erklärungen und Schreibwarnungen dauerhaft; die normale HA-Entitätenliste kann das nicht.
- Bietet eine **kleine, einzeln geprüfte Auswahl** von IWR-Bedienelementen (`number`/`select`) für Raum- und Warmwassersollwerte, Betriebsart, Zeitprogrammauswahl, TWW-ECO/Komfort, HP000-Bivalenztemperatur, dokumentierte Nacht-, Vorlauf-, Warmwasser-Zeit-/Hysterese- und Zusatzstufen-Grenzen, Leisemodus-Stufe und -Uhrzeiten sowie Ein/Aus für Heizen, Warmwasser und erzwungenen Sommerbetrieb. Die meisten Installateur-, Schutz- und Zeitprogrammparameter bleiben nur lesbar. **Es gab keinen Live-Schreibtest an der Anlage des Eigentümers.**

Eine erfolgreiche Modbus-Lesung beweist Lesbarkeit, aber keinen sicheren Fern-Schreibzugriff. Modellbezogene Herstellerbereiche und ungeklärte Grenzen stehen unter [Parameterbereiche](docs/IWR_EHC04_PARAMETER_RANGES.de.md). Der [Schreibfreigabe-Plan](docs/WRITE_RELEASE_PLAN.de.md) benennt für die offenen Werte den jeweils fehlenden Nachweis. [Zonen und Parameter](docs/ZONES_AND_PARAMETERS.md) erläutert die Registerabdeckung; die [HA-Parameteransicht](docs/HA_PARAMETER_CARD.de.md) erklärt Bedienelemente und dauerhaft sichtbare Beschreibungen.

## Installation und Einrichtung

Dieser Fork nutzt dieselbe Home-Assistant-Integrationsdomain `broetje_heating` wie Upstream. **Upstream und Fork nicht als zwei getrennte Live-Integrationen für dasselbe Gateway installieren.** HACS verwendet standardmäßig `main`, sofern keine Release-Version ausgewählt wurde. Änderungen auf einem Entwicklungsbranch werden erst nach dem Merge nach `main` verfügbar; die Version der installierten Integration steht im Manifest.

1. In HACS `https://github.com/danste/ha-broetje-extended` als benutzerdefiniertes Repository der Kategorie **Integration** hinzufügen und installieren. Alternativ den versionierten Ordner `custom_components/broetje_heating` in das Home-Assistant-Konfigurationsverzeichnis kopieren.
2. Home Assistant neu starten und unter **Einstellungen → Geräte & Dienste** die Integration **Brötje Heating Systems** hinzufügen.
3. **IWR/GTW-08** auswählen, die Verbindungsdaten eingeben und **Zonen automatisch erkennen** wählen. Die aktiven Kreise prüfen; die manuelle Auswahl nur nutzen, wenn die Erkennung sie nicht zuverlässig identifiziert.
4. Auf Wunsch eigene Namen für die Kreise eingeben. Sie werden in der lokalen Home-Assistant-Konfiguration gespeichert, nicht in diesem Git-Repository. Später lassen sie sich unter **Konfigurieren → Zonen benennen** ändern.
5. Die angelegten Entitäten vor der Nutzung von Bedienelementen prüfen. Fehlt nach einem vorübergehenden Lesefehler ein gültiger Wert, die Integration bei wiederhergestellter Verbindung neu laden.

Die [Staging-Anleitung](docs/HA_STAGING.de.md) beschreibt den Entwicklungsablauf. Die Integration benötigt Home Assistant und `pymodbus>=3.11.0`; die installierte Version steht im Manifest.

## Herkunft, Änderungen und Lizenz

Die **ursprüngliche Integration** stammt von [Henry Wiechert](https://github.com/henrywiechert/ha-broetje). Dieser Fork behält Code und Git-Historie bei und ergänzt anlagenbezogene IWR-Erkennung, Filterung, Diagnose, Beschreibungen und eng begrenzte Bedienelemente. Die Modelltests des Originalautors werden ausdrücklich nicht als Tests dieses Forks ausgegeben. Dank gilt auch den Mitwirkenden des Originalprojekts, darunter [@der-seemann](https://github.com/der-seemann).

Der Code bleibt unter der [MIT-Lizenz](LICENSE); Copyright- und Erlaubnisvermerk bleiben erhalten. Dieses Projekt ist weder mit Brötje verbunden noch von Brötje unterstützt.
