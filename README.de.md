# Plant Manager für Home Assistant

🇬🇧 [English instructions](README.md)

Aus Sensoren werden Pflanzen: Der Plant Manager fasst die Messwerte eines Pflanzensensors (zum Beispiel Xiaomi Flower Care / MiFlora) zu einem Gerät je Pflanze zusammen, vergleicht sie mit den Grenzwerten der Art und zeigt alles auf einer Dashboard-Karte.

> [!IMPORTANT]
> **Alles in diesem Repository wurde mit KI generiert**: Code, Anleitungen, Übersetzungen, Grenzwerte der Arten und die Pflanzenbilder. Es gibt keine Gewährleistung. Bitte prüfe die Grenzwerte an einer verlässlichen Quelle, bevor du dich darauf verlässt.

![Karte mit vier Demo-Pflanzen](docs/images/card-de.png)

> [!TIP]
> **Importiere zuerst eine Pflanzendatenbank.** Eingebaut sind nur 22 Arten. Mit der kostenlosen Datei von MiFloraDB kommen rund 5.500 dazu, dann musst du kaum noch Grenzwerte selbst eintragen. Einmal herunterladen und nach dem Anlegen des ersten Hubs importieren: [Schritt für Schritt](#pflanzendatenbank-importieren).

## Was dabei ist

- **Integration `plant_manager`**: ein Gerät je Pflanze mit Feuchtigkeit, Temperatur, Licht, Leitfähigkeit und Batterie. Die Grenzwerte kommen aus der Art.
- **Dashboard-Karte `custom:pm-plant-card`**: zeigt einzelne Pflanzen oder automatisch alle Pflanzen eines Hubs. Sie wird mit der Integration geliefert und automatisch geladen, mit grafischem Editor.
- **Hubs** gruppieren Pflanzen, zum Beispiel nach Räumen. Pflanzen lassen sich zwischen ihnen verschieben.
- **Blueprint**: Benachrichtigung über Pflanzen außerhalb ihrer Grenzwerte, täglich oder auf Wunsch von Hand.
- **Sensor-Vorschläge**: Pflanzensensoren, die schon in Home Assistant sind, erscheinen unter „Entdeckt“, bis sie einer Pflanze gehören.
- **Bilder** lädst du direkt im Dialog hoch.
- **22 Arten** sind eingebaut, weitere holst du über [Open Plantbook](https://open.plantbook.io), importierst sie aus einer selbst geladenen Datenbank oder legst sie selbst an.
- Deutsch und Englisch, weitere Sprachen lassen sich in [einer Datei](languages.json) ergänzen.

## Installation

### Über den Marketplace

Es sind zwei Schritte: Der erste Button lädt die Dateien herunter, der zweite richtet die Integration ein.

**Schritt 1: Herunterladen.** Repository im Marketplace öffnen und herunterladen, danach Home Assistant neu starten. Für Repositorys außerhalb des Katalogs braucht der Marketplace ein verbundenes GitHub-Konto.

[![Schritt 1: Dieses Repository im Marketplace öffnen](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Kallimeister&repository=plant-manager&category=integration)

**Schritt 2: Einrichten, erst nach dem Neustart.** Integration hinzufügen und danach den Browser einmal neu laden, damit die Karte verfügbar ist.

[![Schritt 2: Integration Plant Manager hinzufügen](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=plant_manager)

Falls der erste Button nicht geht: **Einstellungen → Marketplace → Über Link hinzufügen**, `https://github.com/Kallimeister/plant-manager` eintragen und den Typ **Integration** wählen.

### Beta-Versionen testen

Neue Versionen erscheinen zuerst als Beta, zum Beispiel `2.1.0b1`. Angeboten werden sie nur, wenn du sie einschaltest: Im Marketplace das Repository öffnen und im Menü mit den drei Punkten **Vorabversionen einschließen** wählen. Danach kommen Betas wie normale Updates. Mit **Vorabversionen ausschließen** im selben Menü bekommst du ab der nächsten stabilen Version wieder nur stabile. Lege vor einer Beta ein Backup an.

### Von Hand

1. `plant_manager.zip` aus dem [neuesten Release](https://github.com/Kallimeister/plant-manager/releases/latest) laden und nach `/config/custom_components/plant_manager/` entpacken.
2. Home Assistant neu starten.
3. **Plant Manager** unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** einrichten.

Die Integration braucht Home Assistant 2026.12 oder neuer. Getestet ist sie mit 2026.12.4.

## Pflanzen einrichten

### Hubs

Ein Hub ist eine Gruppe von Pflanzen in der Integration, zum Beispiel ein Raum. Beim Einrichten gibst du dem ersten einen Namen. Ein einziger Hub genügt, weitere sind freiwillig und praktisch, wenn eine Karte alle Pflanzen eines Raums zeigen soll.

- **Anlegen:** unter **Einstellungen → Geräte & Dienste → Plant Manager** mit **Hub hinzufügen** oder direkt beim Anlegen einer Pflanze mit **Neuen Hub anlegen**. Jeder Name geht nur einmal.
- **Umbenennen oder löschen:** über das Menü mit den drei Punkten am Hub. Löschen entfernt auch alle Pflanzen darin.
- **Pflanze verschieben:** siehe [Pflanze bearbeiten, verschieben und löschen](#5-pflanze-bearbeiten-verschieben-und-löschen).

Der Hub ist unabhängig vom Bereich in Home Assistant. Benachrichtigungen richten sich nach dem Bereich des Pflanzengeräts.

### 1. Pflanze anlegen

**Einstellungen → Geräte & Dienste → Plant Manager** öffnen. Dort gibt es zwei Wege:

- **Vorschlag annehmen:** Sensorgeräte, die Feuchtigkeit und Leitfähigkeit messen und noch zu keiner Pflanze gehören, stehen unter **Entdeckt**. Mit **Hinzufügen** wird daraus eine Pflanze. Vorausgewählt ist der Hub, der wie der Bereich des Sensors heißt. Gibt es noch keinen Hub, ist **Neuen Hub anlegen …** vorausgewählt, und der nächste Schritt fragt nach seinem Namen. Nach dem Anlegen des ersten Hubs erscheinen die Vorschläge nacheinander innerhalb weniger Sekunden. Willst du keine, blendest du den Vorschlag unter **Geräte & Dienste** mit **Ignorieren** dauerhaft aus.
- **Pflanze hinzufügen:** Mit einem Sensorgerät werden Name, Standort und Sensoren vorgeschlagen. Ohne Gerät trägst du alles von Hand ein.

![Übersicht mit einem Vorschlag und vier Pflanzen](docs/images/plants-de.png)

Diese Felder hat jede Pflanze:

| Feld | Bedeutung |
| --- | --- |
| **Hub** | Hub der Pflanze. **Neuen Hub anlegen** fragt danach den **Name des Hubs** ab. |
| **Sensorgerät** | nur beim Anlegen von Hand: füllt Name, Standort und Sensoren aus |
| **Name** | Name des Geräts und der Entitäten. Nenne nur die Pflanze, zum Beispiel „Efeutute links“, und lege den Raum als Bereich des Geräts fest. Home Assistant [setzt Bereich und Name selbst zusammen](https://www.home-assistant.io/docs/configuration/customizing-devices/). Die Entitäts-IDs entstehen einmal aus diesem Namen, zum Beispiel `sensor.efeutute_links_moisture`, und bleiben beim Umbenennen gleich. |
| **Art (lateinischer Name)** | bestimmt die Grenzwerte, siehe [Art wählen](#2-art-wählen) |
| **Bild** oder **Vorhandenes Bild** | freiwillig, siehe [Bild hochladen](#3-bild-hochladen-optional) |
| **Standort** | genaue Stelle im Raum, zum Beispiel „Regal links“. Die Karte zeigt sie rechts neben dem Namen. |
| **Sensor für Bodenfeuchtigkeit**, **Sensor für Leitfähigkeit**, **Sensor für Temperatur**, **Sensor für Licht**, **Sensor für Batterie** | die Entitäten mit den Messwerten. Alle sind freiwillig, es gehen auch Zahlen-Helfer. |

Wird eine Quelle in Home Assistant umbenannt, folgt die Pflanze automatisch.

Jede Pflanze ist danach ein Gerät mit fünf Sensoren: Feuchtigkeit, Leitfähigkeit, Temperatur, Licht und Batterie. Home Assistant führt dafür Verlauf und Langzeitstatistik. Die Attribute `species`, `species_origin` (`own` = eigene, `imported` = importiert, `built_in` = mitgeliefert), `location_note`, `image_path`, `limits`, `chevron_level` und `source_entity` kannst du in Automationen nutzen.

### 2. Art wählen

Die Arten stehen mit ihrem lateinischen Namen in der Liste. Tippen filtert sie.

![Suche in der Artenliste](docs/images/search-de.png)

Fehlt eine Art, gibt es drei Möglichkeiten:

- **Open Plantbook:** Auf [open.plantbook.io](https://open.plantbook.io) kostenlos registrieren und Client-ID und Client-Secret im Plant Manager über das Zahnrad eines Hubs unter **Einstellungen** eintragen. Danach gibst du im Pflanzendialog den lateinischen Namen oder einen Teil davon ein, wählst **Benutzerdefiniertes Element hinzufügen** und danach einen der Treffer. Die Werte gelten als kritische Grenzen, gewarnt wird schon davor, mit denselben [Standardabständen wie beim Datenbank-Import](#pflanzendatenbank-importieren). Die Grenzwerte landen mit Quellenangabe in deiner eigenen Artendatei und lassen sich dort ändern.
- **Datenbank importieren:** Rund 5.500 Arten auf einmal, siehe [Pflanzendatenbank importieren](#pflanzendatenbank-importieren).
- **Selbst anlegen:** Über das Zahnrad eines Hubs unter **Art anlegen oder ändern**.

### 3. Bild hochladen (optional)

![Pflanzendialog mit Bild-Upload](docs/images/plant-de.png)

Im Feld **Bild** wählst du **Bild hochladen** oder legst eine Datei ab. Danach zeigt das Feld das Bild im Format der Karte, also quadratisch. Du verschiebst es mit Maus oder Finger und vergrößerst es mit dem Regler. **Anderes Bild hochladen** ersetzt es, **Neues Bild verwerfen** bringt das bisherige zurück. Bearbeitest du eine Pflanze, zeigt das Feld ihr aktuelles Bild, auch das kannst du zuschneiden.

Das ganze Bild bleibt gespeichert. Beim Bearbeiten der Pflanze kannst du den Ausschnitt deshalb jederzeit neu wählen, auch größer. Schneidest du ein Bild aus deinem eigenen Ordner zu, entsteht der Ausschnitt als Kopie, deine Datei bleibt unverändert. Bilder, die mit 2.0.0b3 zugeschnitten wurden, enthalten nur den damaligen Ausschnitt.

Fehlt das Feld, zeigt die App oder der Browser noch eine ältere Fassung der Seite, zum Beispiel direkt nach einem Update. Dann folgt ein Schritt mit einem Hinweis und dem normalen Upload-Feld von Home Assistant, ohne Zuschneiden. Schließe die App ganz und öffne sie neu oder lade die Seite im Browser neu, damit das Feld wieder erscheint.

Das Bild wird auf höchstens 2048 Pixel verkleinert, ein Ausschnitt auf 1024, und ohne Metadaten gespeichert, also auch ohne Aufnahmeort. Es liegt in der Bild-Ablage von Home Assistant, in der auch die Bilder von Personen liegen, und ist damit im Backup enthalten. Ersetzt oder löschst du die Pflanze oder ihr Bild, räumt die Integration das hochgeladene Bild weg. Das gilt auch, wenn du den Dialog abbrichst. Andere Bilder fasst sie nicht an.

> [!NOTE]
> Home Assistant liefert hochgeladene Bilder ohne Anmeldung aus. Geschützt sind sie durch eine zufällige, nicht erratbare Adresse. Wer die Adresse kennt, kann das Bild öffnen.

Dateien unter `/config/www/plant-pictures/` lassen sich weiterhin als **Vorhandenes Bild** auswählen, auch ein eigener Pfad geht. Der Ordner ist in den [Einstellungen](#einstellungen-der-integration) änderbar. Leerst du das Feld, hat die Pflanze kein Bild.

### 4. Karte hinzufügen

Dashboard bearbeiten, **Karte hinzufügen** wählen und nach **Plant Manager Card** suchen. Unter **Pflanzen der Karte** hast du zwei Möglichkeiten:

- **Alle Pflanzen eines Hubs:** Die Karte zeigt alles, was in diesem **Hub** ist. Neue, umbenannte, verschobene und gelöschte Pflanzen ändern sich automatisch mit. Neue Karten starten so. In der Liste darunter ordnest du die Pflanzen mit **Nach oben** und **Nach unten**, das Auge wechselt zwischen **Pflanze ausblenden** und **Pflanze einblenden**. Beides gilt nur für diese Karte. Ohne eigene Reihenfolge sind die Pflanzen nach Namen sortiert, neue erscheinen am Ende.
- **Einzeln auswählen:** Du bestimmst Pflanzen und Reihenfolge selbst, auch aus verschiedenen Hubs. Nach der Auswahl eines Geräts füllt die Karte Sensoren, Name und Standort aus.

Das Umschalten verwirft die einzeln ausgewählten Pflanzen nicht.

![Karten-Editor](docs/images/editor-de.png)

| Einstellung | YAML | Bedeutung |
| --- | --- | --- |
| **Kartentitel** | `title` | Überschrift der Karte |
| **Kartentitel anzeigen** | `show_title` | Überschrift ein oder aus |
| **Kopfzeile anzeigen** | `show_header` | Zeile mit den Namen der Messwerte |
| **Bilder anzeigen** | `show_images` | Bild links neben den Werten |
| **Pflanzen ohne bekannte Entitäten ausblenden** | `hide_empty` | blendet einzeln ausgewählte Pflanzen aus, für die es keine Sensoren gibt |
| **Standort anzeigen** | `show_location` | Standort rechts neben dem Namen |
| **Art anzeigen** | `show_species` | lateinischer Name unter dem Pflanzennamen, bei neuen Karten eingeschaltet |
| **Pflanzen der Karte**, **Hub** | `hub` | Kennung des Hubs, am einfachsten im Editor wählen. Ohne `hub` gilt die Liste `plants`. |
| in der Liste des Hubs | `order`, `hidden` | Geräte-IDs der Pflanzen in deiner Reihenfolge und die der ausgeblendeten. Sie bleiben gültig, wenn du eine Pflanze umbenennst. |
| **Farben anpassen** | `icon_colors` | eine Farbe je Symbol: `moisture`, `temp`, `light`, `conduct`, `battery`. Ausgeschaltet gilt die Standardfarbe deines Designs. |

Bei einzeln ausgewählten Pflanzen fügt **Pflanze hinzufügen** eine weitere hinzu. Je Pflanze gibt es:

- **Gerät:** die Pflanze aus der Integration. Es füllt die übrigen Felder aus.
- **Feuchtigkeits-Entität**, **Temperatur-Entität**, **Licht-Entität**, **Leitfähigkeits-Entität**, **Batterie-Entität:** überschreiben einzelne Sensoren. Damit zeigt die Karte auch Sensoren, die nicht zum Plant Manager gehören.
- **Name** und **Standort:** eigener Text nur für diese Karte.
- **Eigenes Bild:** gilt nur, solange für die Pflanze keines hochgeladen ist. Leer gilt das Bild der Pflanze.
- Die Symbole für **Nach oben**, **Nach unten** und **Entfernen** ordnen die Liste. **Details anzeigen** und **Details ausblenden** klappen eine Pflanze auf und zu, **Alle ausklappen** und **Alle einklappen** die ganze Liste.

Ein Klick auf einen Messwert öffnet dessen Verlauf. Die Sprache folgt deinem Profil in Home Assistant.

<details>
<summary>YAML-Beispiele</summary>

Alle Pflanzen eines Hubs:

```yaml
type: custom:pm-plant-card
title: Wohnzimmer
show_species: true
hub: 01ABCDEFGHJKMNPQRSTVWXYZ00
```

Einzelne Pflanzen:

```yaml
type: custom:pm-plant-card
title: Meine Pflanzen
show_title: true
show_header: true
show_images: true
show_location: true
show_species: true
hide_empty: true
icon_colors:
  moisture: "#2196f3"
  temp: "#f44336"
  light: "#ffb300"
  conduct: "#4caf50"
plants:
  - name: Monstera
    location: Wohnzimmer
    image: /local/plant-pictures/monstera.png
    moisture: sensor.monstera_moisture
    temp: sensor.monstera_temp
    light: sensor.monstera_light
    conduct: sensor.monstera_conduct
    battery: sensor.monstera_battery
```

Statt der einzelnen Sensoren geht auch `entity: sensor.monstera_moisture`. Die Karte findet die übrigen dann über ihre Endung.
</details>

### 5. Pflanze bearbeiten, verschieben und löschen

Unter **Einstellungen → Geräte & Dienste → Plant Manager** ist jede Pflanze ein eigener Eintrag:

- **Bearbeiten:** Zahnrad an der Pflanze.
- **Verschieben:** Zahnrad an der Pflanze, im Feld **Hub** einen anderen wählen oder **Neuen Hub anlegen**. Entitäts-IDs, Verlauf, Langzeitstatistik, Bereich, Labels, eigene Namen und Bild bleiben erhalten, Karten und Automationen funktionieren weiter. Die Pflanzen beider Hubs sind dabei kurz nicht verfügbar.
- **Löschen:** Menü mit den drei Punkten an der Pflanze. Ihr Sensor wird danach wieder unter **Entdeckt** vorgeschlagen.

## Was die Pfeile bedeuten

| Pfeil | Bedeutung | Grenze |
| --- | --- | --- |
| einer nach unten, orange | zu niedrig | unter `low1` |
| zwei nach unten, rot | kritisch niedrig | unter `low2` |
| einer nach oben, orange | zu hoch | über `high1` |
| zwei nach oben, rot | kritisch hoch | über `high2` |

Automationen können das Attribut `chevron_level` jedes Sensors nutzen: `-2`, `-1`, `0`, `1` oder `2`.

## Einstellungen der Integration

Das Zahnrad an einem Hub öffnet dieses Menü:

- **Einstellungen**
  - **Datei mit eigenen Arten:** Speicherort der [Artenprofile](#artenprofile).
  - **Bilderordner:** Ordner für **Vorhandenes Bild**.
  - **Open Plantbook: Client-ID** und **Open Plantbook: Client-Secret:** dein Zugang für die [Artensuche](#2-art-wählen). Er wird beim Speichern geprüft.
- **Art anlegen oder ändern:** Grenzwerte je Messwert eintragen, jeweils zu niedrig, kritisch niedrig, zu hoch und kritisch hoch. Leere Felder werden nicht geprüft.
- **Pflanzendatenbank importieren:** siehe [unten](#pflanzendatenbank-importieren).
- **Importierte Datenbank entfernen:** erscheint nach einem Import. Pflanzen mit einer importierten Art behalten ihre Messwerte, haben dann aber keine Grenzwerte mehr.

Arten und Einstellungen gelten für alle Hubs, egal bei welchem Hub du sie einträgst.

## Artenprofile

```json
{
  "meta": { "battery_warn": 10 },
  "profiles": {
    "Rhaphidophora tetrasperma": {
      "moisture": { "low2": 18, "low1": 25, "high1": 55, "high2": 65 },
      "conduct": { "low2": 300, "low1": 350, "high1": 1600, "high2": 1800 },
      "temp": { "low2": 13, "low1": 16, "high1": 29, "high2": 32 },
      "light": { "low2": 300, "low1": 400, "high1": 10000, "high2": 12000 }
    }
  }
}
```

Profile nur mit `min` und `max` funktionieren auch: Bis 20 % außerhalb gilt der Wert als zu niedrig oder zu hoch, darüber hinaus als kritisch. Für die Batterie gibt es mit `battery_warn` einen Warnwert für alle Pflanzen. Die eigene Datei hat Vorrang vor importierten und mitgelieferten Arten mit demselben Namen. Sollen nur die importierten gelten, trage unter **Datei mit eigenen Arten** eine andere, noch nicht vorhandene Datei ein, zum Beispiel `/config/plant_manager/meine_arten.json`. Die alte Datei bleibt liegen.

Die eigene Datei liegt unter `/config/plant_manager/custom_profiles.json`, der Pfad ist in den Einstellungen änderbar. [`examples/custom_profiles.json`](examples/custom_profiles.json) zeigt den Aufbau. Ein fehlerhaftes Profil wird ausgelassen und unter **Einstellungen → Reparaturen** gemeldet, alle anderen funktionieren weiter. Ist die ganze Datei nicht lesbar, gelten bis zur Korrektur nur die eingebauten Arten.

## Pflanzendatenbank importieren

[MiFloraDB](https://github.com/khronimo/MiFloraDB) enthält Grenzwerte für rund 5.500 Arten. Die Daten sind **nicht Teil dieses Repositorys**, du lädst sie selbst:

1. Die Datei [`PlantDB_5335_U0.csv`](https://github.com/khronimo/MiFloraDB/blob/HEAD/PlantDB_5335_U0.csv) auf GitHub öffnen und rechts oben über das Symbol **Download raw file** auf deinem Gerät speichern. Die Datei nicht mit Excel öffnen und neu speichern, das kann die Werte verändern.
2. Unter **Einstellungen → Geräte & Dienste → Plant Manager** das Zahnrad eines Hubs öffnen, **Pflanzendatenbank importieren** wählen und die Datei auswählen.
3. Mit **OK** starten. Danach steht dort, wie viele Arten übernommen und welche Zeilen ausgelassen wurden.
4. Beim Anlegen oder Bearbeiten einer Pflanze die Art suchen, zum Beispiel `Monstera`.

Danach stehen die Arten mit ihren lateinischen Namen in der Suche. Die Werte der Datenbank gelten als **kritische** Grenzen. Die Warnung beginnt um einen Abstand früher:

| Messwert | Abstand | Beispiel: Datenbank | Warnung |
| --- | --- | --- | --- |
| Feuchtigkeit | 5 Prozentpunkte | 20 bis 60 % | unter 25 %, über 55 % |
| Temperatur | 2 °C | 10 bis 32 °C | unter 12 °C, über 30 °C |
| Leitfähigkeit | 150 µS/cm | 300 bis 2000 µS/cm | unter 450, über 1850 µS/cm |
| Licht | 20 % der Grenze | 1000 bis 20000 lx | unter 1200, über 16000 lx |

**Abstand Feuchtigkeit**, **Abstand Leitfähigkeit**, **Abstand Temperatur** und **Abstand Licht** lassen sich beim Import einstellen. Um sie später zu ändern, öffnest du denselben Dialog und lässt das Feld **CSV-Datei** leer. Ist der Bereich einer Art zu schmal dafür, werden sie verkleinert. Fehlerhafte Zeilen werden ausgelassen und nach dem Import genannt. Eigene Arten haben immer Vorrang und werden nicht verändert. Der Import lässt sich im selben Menü wieder entfernen.

> [!WARNING]
> MiFloraDB nennt als Lizenz GPL-3.0, beschreibt die Daten aber selbst als Kopie aus der Xiaomi-App. Ob sie frei weitergegeben werden dürfen, ist deshalb unklar. Nutze sie nur für dich.

## Benachrichtigungen

[![Blueprint importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FKallimeister%2Fplant-manager%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant_manager%2Fplant_notifications_de.yaml)

Der Blueprint meldet Pflanzen, deren Werte außerhalb der Grenzen liegen. Neue Pflanzen sind automatisch dabei. Es gibt ihn auch [auf Englisch](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FKallimeister%2Fplant-manager%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant_manager%2Fplant_notifications_en.yaml), die Einstellungen sind dieselben.

**Einfachster Fall:** einen Empfänger mit Namen und deinem Handy anlegen. Er bekommt täglich um 19 Uhr eine Nachricht mit allen auffälligen Pflanzen.

| Einstellung | Bedeutung |
| --- | --- |
| **Empfänger** | beliebig viele, mit den Feldern aus der nächsten Tabelle |
| **Uhrzeit**, **Wochentage** | wann die tägliche Prüfung läuft |
| **Messwerte** | Feuchtigkeit, Leitfähigkeit, Temperatur, Licht, Batterie. Voreingestellt sind die ersten beiden. |
| **Grenzen** | zu niedrig, zu hoch oder beides. Voreingestellt ist zu niedrig. |
| **Nur kritische Werte melden** | lässt Werte im Warnbereich weg |
| **Messwert und Grenzwert nennen** | bei kritischen Werten, bei allen Meldungen oder nie, zum Beispiel „Monstera: 12 < 15 %“ |
| **Fehlende Messwerte melden** | nennt Pflanzen ohne Wert, zum Beispiel wegen leerer Batterie |
| **Nachricht senden, wenn alles in Ordnung ist** | nur bei Prüfungen von Hand, immer oder nie |
| **Eine Nachricht je Raum** | sonst kommt alles in einer gemeinsamen Nachricht |
| **Titel**, **Datumsformat** | `{area}` steht für den Raum, `{date}` für das Datum |
| **Statt des Raums in einer gemeinsamen Nachricht**, **Pflanzen ohne Raum** | Bezeichnungen, wenn es keinen Raum gibt |
| **Kritisch zu niedrig**, **Niedrig**, **Kritisch zu hoch**, **Hoch**, **Kein Messwert**, **Alles in Ordnung** | Texte der Nachricht |

| Feld je Empfänger | Bedeutung |
| --- | --- |
| **Name** | frei wählbar |
| **Geräte (Benachrichtigungs-Entitäten)** | zum Beispiel ein Handy mit der Companion App |
| **Oder eine Aktion** | zum Beispiel `notify.familie`. Die Aktion muss es geben, sonst bricht der Lauf dort ab. |
| **Eigene Räume** | nach dem Bereich des Pflanzengeräts. Ohne Räume kommen alle Pflanzen, auch die ohne Bereich. |
| **Täglich trotzdem alle Räume melden** | die eigenen Räume gelten dann nur für die Prüfung von Hand mit `scope: mine` |
| **Person** | nur für Prüfungen von Hand mit `scope` nötig |

**Prüfung von Hand:** Löse dieses Ereignis aus, zum Beispiel mit einem Skript auf dem Dashboard. Ohne `scope` geht die Meldung an alle wie bei der täglichen Prüfung. Mit `scope: mine` oder `scope: all` bekommt sie nur, wer das Skript startet: `mine` meldet die eigenen Räume, `all` alle. Dafür muss beim Empfänger die Person eingetragen sein.

```yaml
actions:
  - event: plant_manager_check
    event_data:
      scope: mine
```

## Umstieg von Plant Card 1.0.0

Dieses Repository ist der Nachfolger der Dashboard-Karte [Plant Card](https://github.com/Kallimeister/plant-card) (`custom:plant-card`). Du musst nicht umsteigen, die alte Karte bleibt, wie sie ist. Beide können gleichzeitig installiert sein, denn ihre Karten haben verschiedene Namen.

Zum Umsteigen installierst du den Plant Manager wie oben beschrieben, legst deine Pflanzen an und fügst die Karte `custom:pm-plant-card` zum Dashboard hinzu. Nutzt kein Dashboard mehr die alte Karte, deinstallierst du Plant Card im Marketplace. Einstellungen der alten Karte werden nicht übernommen.

## Update von 0.2.3

Die von Hand kopierte Fassung 0.2.3 wird beim ersten Start umgestellt: Jede Pflanze wird ein eigener Eintrag. Entitäts-IDs, Verlauf, Bereiche, Labels und eigene Namen bleiben erhalten.

1. Vorher ein Backup anlegen.
2. Die Dashboard-Ressource der alten Karte entfernen. Dashboards bleiben unverändert.
3. Das Repository im Marketplace als **Integration** herunterladen, es ersetzt den Ordner `/config/custom_components/plant_manager/`. Die Integration vorher **nicht** löschen.
4. Home Assistant neu starten und den Browser neu laden.

Es ändern sich die Anzeigenamen der Sensoren (zum Beispiel „Feuchtigkeit“ statt „Moisture“), falls du keinen eigenen vergeben hast. Die Langzeitstatistik beginnt mit dem Update, ältere Werte trägt Home Assistant nicht nach. Ein Weg zurück auf 0.2.3 ist möglich, danach fehlen aber Pflanzen und Änderungen, die erst mit 2.0.0 dazugekommen sind.

## Sprache ergänzen

1. In [`languages.json`](languages.json) den Block `en` kopieren, nach dem Sprachkürzel benennen (zum Beispiel `fr`) und die Texte übersetzen. Fehlende Texte erscheinen auf Englisch.
2. `npm install` und `npm run build` ausführen. Das schreibt die Karte, den Blueprint der Sprache und die Dateien unter `translations/`, die Home Assistant verlangt.
3. Einen Pull Request öffnen.

## Entwicklung

| Pfad | Inhalt |
| --- | --- |
| `custom_components/plant_manager/` | Integration, mit der gebauten Karte in `www/` |
| `src/` | Quellcode der Karte |
| `src/blueprint.yaml` | Vorlage der Blueprints |
| `languages.json` | alle Texte von Integration, Karte, Editor und Blueprint |
| `blueprints/`, `examples/` | gebaute Blueprints und Beispiel für Artenprofile |

`npm run build` erzeugt die generierten Dateien, `npm run check` prüft Version, Changelog, generierte Dateien und Anleitungen. `sh scripts/test.sh` testet die Dialoge, auch ganz ohne Hub. Dafür ist Python 3.14 nötig, installiert wird eine Testfassung von Home Assistant, am besten in einer virtuellen Umgebung. Zu jeder Änderung an einer Funktion gehören beide READMEs und das Changelog. Die Prüfung schlägt fehl, wenn eine Einstellung aus der Oberfläche in einem README fehlt, und GitHub weist auf Änderungen am Code ohne Änderung an README und Changelog hin. Die Versionsnummer steht nur in `manifest.json` und folgt [Semantic Versioning](https://semver.org/lang/de/).

### Releases

| Branch | Inhalt | Version | Release auf GitHub |
| --- | --- | --- | --- |
| `beta` | neue Änderungen zum Testen | `2.1.0b1`, `2.1.0b2` | Vorabversion |
| `main` | letzter stabiler Stand | `2.1.0` | neueste Version |

1. Änderungen auf `beta` sammeln und im Changelog in einem Abschnitt für die nächste Beta eintragen, zum Beispiel `2.1.0b2`, mit `unreleased` statt Datum. Dort steht nur, was seit der Version davor neu ist.
2. In `manifest.json` die Beta-Nummer und im Changelog das Datum setzen, `npm run build` ausführen und hochladen. Unter **Actions → Release → Run workflow** den Branch `beta` wählen.
3. Läuft die Beta gut: in `manifest.json` das `b1` entfernen, im Changelog einen Abschnitt mit allen Änderungen seit der letzten stabilen Version anlegen, bauen und `beta` nach `main` übernehmen. Den Ablauf **Release** auf `main` starten.

Der Ablauf prüft alles, nimmt den Abschnitt der Version aus dem Changelog als Beschreibung, weist einen Beta-Abschnitt mit wiederholten Einträgen zurück und lehnt eine Version ab, die nicht zum Branch passt.

## Quellen und Lizenzen

**Dieses Repository** steht unter der [MIT-Lizenz](LICENSE). Pflanzenbilder und Icon wurden für dieses Projekt mit KI als Grafik erstellt und nicht aus dem Netz übernommen.

**Eingebaute Arten:** Die Grenzwerte sind mit KI geschätzt und keine Messreihen. Belegt ist die Orientierung an folgenden Seiten:

| Art | Herangezogene Seiten |
| --- | --- |
| *Crassula ovata* | Harvest to Table, Gartenjournal, Plantura, Grüne Schule der Universität Wien, Soltech |
| *Pilosocereus pachycladus* | British Cactus & Succulent Society, Royal Horticultural Society, Mountain Crest Gardens |
| *Rhaphidophora tetrasperma* | leafyplace.com, epicgardening.com |

Bei den übrigen Arten ist die Herkunft der einzelnen Werte nicht dokumentiert.

**Open Plantbook:** Werte von [Open Plantbook](https://open.plantbook.io) sind nicht Teil dieses Repositorys. Sie werden nur mit deinem eigenen Zugang abgefragt und in deiner eigenen Datei gespeichert, dort mit Quellenangabe. Eine Lizenz für die Daten haben wir auf der Seite nicht gefunden. Kläre deshalb die Bedingungen, bevor du übernommene Werte weitergibst.

**Bewusst nicht enthalten** sind Werte aus der Datenbank der Xiaomi-App Flower Care und Kopien davon wie [MiFloraDB](https://github.com/khronimo/MiFloraDB), weil die Rechte daran nicht geklärt sind. Du kannst eine selbst geladene Datei [importieren](#pflanzendatenbank-importieren), sie bleibt in deinem Home Assistant.

## Hilfe und Lizenz

Probleme bitte als [Issue](https://github.com/Kallimeister/plant-manager/issues) melden. Lizenz: [MIT](LICENSE).
