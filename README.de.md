# Plant Manager für Home Assistant

🇬🇧 [English instructions](README.md)

Aus Sensoren werden Pflanzen: Der Plant Manager fasst die Messwerte eines Pflanzensensors (zum Beispiel Xiaomi Flower Care / MiFlora) zu einem Gerät je Pflanze zusammen, vergleicht sie mit den Grenzwerten der Art und zeigt alles auf einer Dashboard-Karte.

> [!IMPORTANT]
> **Alles in diesem Repository wurde mit KI generiert**: Code, Anleitungen, Übersetzungen, Beispielwerte und die Pflanzenbilder. Es gibt keine Gewährleistung. Bitte prüfe Grenzwerte an einer verlässlichen Quelle, bevor du dich darauf verlässt.

![Karte mit vier Demo-Pflanzen](docs/images/card-de.png)

> [!TIP]
> **Hole dir zuerst Pflanzenarten.** Der Plant Manager bringt selbst keine Arten mit, die Liste ist am Anfang leer. Es gibt zwei Wege, die sich auch zusammen nutzen lassen:
>
> 1. **Datenbank importieren:** die kostenlose Datei von MiFloraDB mit rund 5.500 Arten einmal herunterladen und gleich bei der Einrichtung importieren, [Schritt für Schritt](#pflanzendatenbank-importieren).
> 2. **Open Plantbook:** mit einem kostenlosen Zugang einzelne Arten [direkt im Pflanzendialog suchen](#2-art-wählen).
>
> Die Einrichtung fragt danach, bevor du den ersten Hub anlegst.

## Was dabei ist

- **Pfeile zeigen auf einen Blick, was einer Pflanze fehlt:** zu niedrig, zu hoch oder kritisch, für jeden Messwert, siehe [Was die Pfeile bedeuten](#was-die-pfeile-bedeuten). Beim Licht zählt die Menge eines ganzen Tages und nicht der augenblickliche Wert.
- **Integration `plant_manager`**: ein Gerät je Pflanze mit Feuchtigkeit, Temperatur, Licht, Leitfähigkeit und Batterie. Die Grenzwerte kommen aus der Art.
- **Dashboard-Karte `custom:pm-plant-card`**: zeigt einzelne Pflanzen oder automatisch alle Pflanzen eines Hubs oder Raums. Sie wird mit der Integration geliefert und automatisch geladen, mit grafischem Editor.
- **Hubs** gruppieren Pflanzen, zum Beispiel nach Räumen. Pflanzen lassen sich zwischen ihnen verschieben, und jeder Hub zählt, wie viele Pflanzen Wasser brauchen.
- **Gießen** erkennt die Integration am Anstieg der Bodenfeuchte und schätzt, [wann es das nächste Mal nötig ist](#prognose-für-das-nächste-gießen). Sensoren, die nichts mehr melden, fallen auf.
- **Blueprint**: Benachrichtigung über Pflanzen außerhalb ihrer Grenzwerte, täglich oder auf Wunsch [mit einem Button auf dem Dashboard](#prüfung-von-hand-mit-buttons-auf-dem-dashboard). Die Integration legt ihn selbst in deiner Sprache ab.
- **Sensor-Vorschläge**: Pflanzensensoren, die schon in Home Assistant sind, erscheinen unter „Entdeckt“, bis sie einer Pflanze gehören.
- **Bilder** lädst du direkt im Dialog hoch.
- **Arten** kommen aus der Datenbank [MiFloraDB](https://github.com/khronimo/MiFloraDB) mit rund 5.500 Arten, die du einmal selbst herunterlädst und [importierst](#pflanzendatenbank-importieren), oder einzeln über [Open Plantbook](https://open.plantbook.io). Du kannst sie auch selbst anlegen. Für einzelne Pflanzen gehen auch eigene Grenzwerte.
- **Sprachen:** Deutsch, Englisch, Französisch, Italienisch, Niederländisch, Polnisch, Portugiesisch (Brasilien) und Spanisch. Alle Texte sind maschinell erstellt, auch die deutschen und englischen. Neue Sprachen und Korrekturen kannst du [über GitHub vorschlagen](#sprache-ergänzen).

## Was die Pfeile bedeuten

| Pfeil | Bedeutung | Grenze |
| --- | --- | --- |
| einer nach unten, orange | zu niedrig | unter `low1` |
| zwei nach unten, rot | kritisch niedrig | unter `low2` |
| einer nach oben, orange | zu hoch | über `high1` |
| zwei nach oben, rot | kritisch hoch | über `high2` |

Automationen können das Attribut `chevron_level` jedes Sensors nutzen: `-2`, `-1`, `0`, `1` oder `2`. Die Namen der Grenzen kommen aus den [Artenprofilen](#artenprofile).

### Licht

Der augenblickliche Lichtwert sagt wenig: Nachts ist es immer dunkel, mittags fast immer hell. Bewertet wird deshalb so:

- **Zu dunkel** richtet sich nach der **Lichtmenge am Tag** in mmol/m², gemittelt über die letzten 7 vollen Tage. Einzelne trübe Tage ändern die Bewertung kaum. Nach dem Anlegen einer Pflanze braucht es mindestens 3 volle Tage mit Messwerten, bis dahin gibt es keinen Pfeil und die Karte zeigt statt der Lichtmenge einen Strich. Hatte der Sensor vorher schon eine Statistik in Home Assistant, zählt sie mit.
- **Zu hell** richtet sich nach der **hellsten Stunde** der letzten 24 Stunden in lx.
- **Grundwert:** Viele Sensoren melden auch im Dunkeln Licht. Die im Schnitt dunkelste Uhrzeit gilt als Grundwert und wird von der Lichtmenge abgezogen, so zählt die Nacht nicht mit. Brennt eine Lampe rund um die Uhr, wird ihr Licht deshalb auch nicht gezählt.
- **Umrechnung:** 1 lx entspricht 0,0185 µmol/m² je Sekunde, das gilt für Sonnenlicht. Bei LED-Pflanzenlampen weicht es ab.
- **Woher der Grenzwert kommt:** Gemessen wird immer die Tagesmenge. Verglichen wird sie mit der kleinsten Tagesmenge der Art in mmol/m², die in MiFloraDB schon enthalten ist.
- **Arten ohne eigene Tagesmenge:** Kennt eine Art nur einen kleinsten Lux-Wert, fehlt die Angabe, wie lange er am Tag erreicht werden soll. Dann gilt als Näherung 1 lx = 1 mmol/m² am Tag, aus mindestens 1000 lx werden also mindestens 1000 mmol/m². Das passt zu MiFloraDB: Dort haben rund 5.500 Arten beide Angaben, und ihr Verhältnis liegt im Mittel (Median) bei 1,0 und bei 80 % der Arten zwischen etwa 0,7 und 1,5.

Die Karte zeigt die Lichtmenge am Tag. Mit der Einstellung **Licht anzeigen als** zeigt sie stattdessen die aktuelle Helligkeit in lx. An Pfeil und Benachrichtigungen ändert das nichts. Zeigst du mit der Maus auf die Zahl, stehen dort in beiden Fällen die Lichtmenge, die Grenze und die Zahl der Tage. Meldet der Pfeil „zu hell“, steht dort die hellste Stunde. Im Winter sind viele Zimmerpflanzen nach diesen Werten zu dunkel, auch am Fenster.

Die Rechnung nutzt die Langzeitstatistik von Home Assistant. Der **Recorder** muss dafür laufen, das ist die Voreinstellung.

### Gegossen und keine Daten

- **Gegossen:** Steigt die Bodenfeuchte um mindestens 5 Prozentpunkte über den höchsten Wert der letzten 24 Stunden und bleibt sie mindestens zwei Stunden dort, gilt die Pflanze als gegossen. Das steht deshalb erst nach ein bis zwei Stunden in der Karte und ist auf etwa eine Stunde genau. Kleine Mengen, die der Sensor kaum bemerkt, fehlen.
- **Keine Daten seit …:** Meldet kein Sensor einer Pflanze seit 24 Stunden etwas, zeigt die Karte den Zeitpunkt des letzten Werts. Meist ist die Batterie leer oder der Sensor außer Reichweite.
- **Datum und Uhrzeit:** Die Karte richtet sich nach deinem Home-Assistant-Profil: Sprache, Datumsformat, Uhrzeitformat und Zeitzone. In den Benachrichtigungen stellst du das Datumsformat in der Automation ein, siehe [Benachrichtigungen](#benachrichtigungen).

### Prognose für das nächste Gießen

Mit **Prognose für das nächste Gießen anzeigen** schätzt die Karte, wann die Bodenfeuchte die Warngrenze der Pflanze erreicht. Grundlage ist, wie schnell die Erde trocknet: der Mittelwert (Median) früherer Trockenphasen der letzten 60 Tage, einige Tage nach dem Gießen zur Hälfte auch die aktuelle Trockenphase.

Je weiter weg, desto ungenauer wird die Schätzung. Deshalb nennt die Karte nur auf kurze Sicht einzelne Tage. Nachgerechnet mit Messwerten von 20 Sensoren aus 6 bis 18 Monaten:

| Anzeige | So oft traf sie zu |
| --- | --- |
| Gießen etwa heute, etwa morgen, in etwa 2 oder 3 Tagen | in rund 80 % der Fälle höchstens 2 Tage daneben |
| Gießen in etwa 4 bis 7 Tagen | in gut der Hälfte der Fälle, sonst meist später |
| Gießen erst in über einer Woche | in rund 85 % der Fälle |

- **Jetzt gießen** steht da, wenn die Feuchtigkeit schon unter der Grenze liegt. Sind die Warnungen als Text eingeschaltet, steht dort stattdessen „zu trocken“.
- **Keine Prognose** gibt es bei neuen Pflanzen ohne Verlauf (etwa eine Woche lang), ohne Grenzwert, ohne Daten und wenn die Erde nicht erkennbar trocknet.
- Kommt der Termin immer zu früh oder zu spät, passt die Warngrenze der Art nicht zur Pflanze. Dafür gibt es **Eigene Grenzwerte**. Heizung, Sommer oder Umtopfen ändern das Trocknen ebenfalls, daran passt sich die Prognose nach und nach an.

## Installation

### Über den Marketplace

Es sind zwei Schritte: Der erste Button lädt die Dateien herunter, der zweite richtet die Integration ein.

**Schritt 1: Herunterladen.** Repository im Marketplace öffnen und herunterladen, danach Home Assistant neu starten. Für Repositorys außerhalb des Katalogs braucht der Marketplace ein verbundenes GitHub-Konto.

[![Schritt 1: Dieses Repository im Marketplace öffnen](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Kallimeister&repository=plant-manager&category=integration)

**Schritt 2: Einrichten, erst nach dem Neustart.** Integration hinzufügen und danach den Browser einmal neu laden, damit die Karte verfügbar ist.

[![Schritt 2: Integration Plant Manager hinzufügen](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=plant_manager)

Falls der erste Button nicht geht: **Einstellungen → Marketplace → Über Link hinzufügen**, `https://github.com/Kallimeister/plant-manager` eintragen und den Typ **Integration** wählen.

### Nach einem Update

Home Assistant neu starten. Seiten und Apps, die dabei offen waren, laufen mit der alten Fassung der Karte weiter. Sie zeigen deshalb unten einen Hinweis mit **Neu laden**.

### Beta-Versionen testen

Neue Versionen erscheinen zuerst als Beta, zum Beispiel `2.1.0b1`. Angeboten werden sie nur, wenn du sie einschaltest: Im Marketplace das Repository öffnen und im Menü mit den drei Punkten **Vorabversionen einschließen** wählen. Danach kommen Betas wie normale Updates. Mit **Vorabversionen ausschließen** im selben Menü bekommst du ab der nächsten stabilen Version wieder nur stabile. Lege vor einer Beta ein Backup an.

### Von Hand

1. `plant_manager.zip` aus dem [neuesten Release](https://github.com/Kallimeister/plant-manager/releases/latest) laden und nach `/config/custom_components/plant_manager/` entpacken.
2. Home Assistant neu starten.
3. **Plant Manager** unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** einrichten.

Die Integration braucht Home Assistant 2026.12 oder neuer. Getestet ist sie mit 2026.12.4.

## Pflanzen einrichten

### Pflanzendaten bei der Einrichtung

Solange es noch keinen Hub und keine Arten gibt, fragt die Einrichtung zuerst nach den Pflanzendaten:

- **Pflanzendatenbank importieren:** CSV-Datei wählen, siehe [Schritt für Schritt](#pflanzendatenbank-importieren).
- **Open Plantbook verbinden:** Client-ID und Client-Secret eintragen, siehe [Art wählen](#2-art-wählen).
- **Ohne Pflanzendaten weiter:** Das geht auch, die Pflanzen haben dann erst einmal keine Grenzwerte.

![Einrichtung: Auswahl der Pflanzendaten](docs/images/setup-de.png)

Danach benennst du den ersten Hub und legst Pflanzen an. Ohne Datei oder Zugang geht es zurück zur Auswahl. Beides steht später auch im [Zahnrad eines Hubs](#einstellungen-der-integration). Brichst du nach dem Import ab, bleiben die Arten erhalten, und die Frage entfällt beim nächsten Mal.

### Hubs

Ein Hub ist eine Gruppe von Pflanzen in der Integration, zum Beispiel ein Raum. Beim Einrichten gibst du dem ersten einen Namen. Mit mehreren Hubs ordnest du deine Pflanzen zum Beispiel nach Räumen. Ein einziger Hub genügt aber auch, denn Karten und Benachrichtigungen können ebenso nach dem Raum in Home Assistant gehen.

- **Anlegen:** unter **Einstellungen → Geräte & Dienste → Plant Manager** mit **Hub hinzufügen** oder direkt beim Anlegen einer Pflanze mit **Neuen Hub anlegen**. Jeder Name geht nur einmal.
- **Umbenennen oder löschen:** über das Menü mit den drei Punkten am Hub. Löschen entfernt auch alle Pflanzen darin.
- **Pflanze verschieben:** siehe [Pflanze bearbeiten, verschieben und löschen](#5-pflanze-bearbeiten-verschieben-und-löschen).

- **Raum und Labels für alle Pflanzen zuweisen:** steht im Zahnrad des Hubs. Der gewählte **Raum** ersetzt den bisherigen jeder Pflanze im Hub, leer bleibt er unverändert. **Labels** kommen dazu, vorhandene bleiben erhalten.

Der Hub ist nicht der Bereich in Home Assistant: Eine Pflanze in den Hub „Küche“ zu legen, ändert ihren Bereich nicht. Den Raum wählst du im Pflanzendialog oder für den ganzen Hub auf einmal.

Jeder Hub hat einen Sensor **Brauchen Wasser**, zum Beispiel `sensor.wohnzimmer_needs_water`. Er zählt die Pflanzen, deren Feuchtigkeit unter der Grenze liegt. Seine Attribute nennen sie beim Namen: `plants` (alle, die Wasser brauchen), `critical` (davon die kritischen), `other_problems` (Pflanzen, bei denen ein anderer Messwert außerhalb liegt) und `no_data` (Pflanzen ohne Daten). Damit lassen sich eigene Karten und Automationen bauen.

### 1. Pflanze anlegen

**Einstellungen → Geräte & Dienste → Plant Manager** öffnen. Dort gibt es zwei Wege:

- **Vorschlag annehmen:** Sensorgeräte, die Feuchtigkeit und Leitfähigkeit messen und noch zu keiner Pflanze gehören, stehen unter **Entdeckt**. Mit **Hinzufügen** wird daraus eine Pflanze. Vorausgewählt sind der Raum des Sensors und der Hub, der genauso heißt. Gibt es noch keinen Hub, ist **Neuen Hub anlegen …** vorausgewählt, und der nächste Schritt fragt nach seinem Namen. Nach dem Anlegen des ersten Hubs erscheinen die Vorschläge nacheinander innerhalb weniger Sekunden. Willst du keine, blendest du den Vorschlag unter **Geräte & Dienste** mit **Ignorieren** dauerhaft aus.
- **Pflanze hinzufügen:** Mit einem Sensorgerät werden Name, Raum und Sensoren vorgeschlagen. Ohne Gerät trägst du alles von Hand ein.

![Übersicht mit einem Vorschlag und vier Pflanzen](docs/images/plants-de.png)

Diese Felder hat jede Pflanze:

| Feld | Bedeutung |
| --- | --- |
| **Hub** | Hub der Pflanze. **Neuen Hub anlegen** fragt danach den **Name des Hubs** ab. |
| **Sensorgerät** | nur beim Anlegen von Hand: füllt Name, Raum und Sensoren aus |
| **Name** | Name des Geräts und der Entitäten. Nenne nur die Pflanze, zum Beispiel „Efeutute links“, denn der Raum hat ein eigenes Feld. Home Assistant [setzt Bereich und Name selbst zusammen](https://www.home-assistant.io/docs/configuration/customizing-devices/). Die Entitäts-IDs entstehen einmal aus diesem Namen, zum Beispiel `sensor.efeutute_links_moisture`, und bleiben beim Umbenennen gleich. |
| **Art (lateinischer Name)** | freiwillig, bestimmt die Grenzwerte, siehe [Art wählen](#2-art-wählen) |
| **Bild** oder **Vorhandenes Bild** | freiwillig, siehe [Bild hochladen](#3-bild-hochladen-optional) |
| **Raum** | Bereich in Home Assistant, dem das Gerät der Pflanze zugeordnet wird. Vorgeschlagen wird der des Sensors, sonst der gemeinsame Raum aller Pflanzen im Hub. |
| **Labels** | Labels für das Gerät der Pflanze. Vorgeschlagen werden die, die alle Pflanzen des Hubs haben. |
| **Standort** | freiwillig, genaue Stelle im Raum, zum Beispiel „Regal links“. Die Karte zeigt sie rechts neben dem Namen. |
| **Sensor für Bodenfeuchtigkeit**, **Sensor für Leitfähigkeit**, **Sensor für Temperatur**, **Sensor für Licht**, **Sensor für Batterie** | die Entitäten mit den Messwerten. Alle sind freiwillig, es gehen auch Zahlen-Helfer. |
| **Eigene Grenzwerte** | aufklappbar, Grenzen nur für diese Pflanze, siehe [Eigene Grenzwerte](#eigene-grenzwerte-für-eine-pflanze) |

Raum und Labels werden nur beim Speichern des Dialogs gesetzt. Änderst du sie später direkt am Gerät, bleibt das so, und der Dialog zeigt beim nächsten Öffnen den aktuellen Stand.

Wird eine Quelle in Home Assistant umbenannt, folgt die Pflanze automatisch.

Jede Pflanze ist danach ein Gerät mit fünf Sensoren: Feuchtigkeit, Leitfähigkeit, Temperatur, Licht und Batterie. Home Assistant führt dafür Verlauf und Langzeitstatistik. Die Attribute `species`, `species_origin` (`own` = eigene, `imported` = importiert), `own_limits` (hat diese Pflanze eigene Grenzen), `location_note`, `image_path`, `limits`, `chevron_level` und `source_entity` kannst du in Automationen nutzen. Dazu kommen:

| Attribut | Sensor | Bedeutung |
| --- | --- | --- |
| `last_watered` | Feuchtigkeit | wann zuletzt gegossen wurde, siehe [Gegossen und keine Daten](#gegossen-und-keine-daten) |
| `water_in_days` | Feuchtigkeit | Tage bis zur Warngrenze, siehe [Prognose für das nächste Gießen](#prognose-für-das-nächste-gießen). Leer ohne Prognose. |
| `no_data_since` | alle | nur vorhanden, wenn die Pflanze keine Daten mehr bekommt: Zeitpunkt des letzten Werts |
| `light_sum` | Licht | Lichtmenge am Tag in mmol/m², Schnitt der letzten Tage |
| `light_days` | Licht | aus wie vielen Tagen der Schnitt stammt |
| `light_base` | Licht | abgezogener Grundwert in lx |
| `light_peak` | Licht | hellste Stunde der letzten 24 Stunden in lx |
| `level_since` | Licht | seit wann die Bewertung gilt |
| `rated_value`, `rated_unit` | Licht | der Wert, zu dem der Pfeil gehört, und seine Einheit |

### 2. Art wählen

Die Arten stehen mit ihrem lateinischen Namen in der Liste. Tippen filtert sie.

![Suche in der Artenliste](docs/images/search-de.png)

Am Anfang ist die Liste leer. So kommen Arten hinein:

- **Open Plantbook:** Auf [open.plantbook.io](https://open.plantbook.io) kostenlos registrieren und Client-ID und Client-Secret im Plant Manager über das Zahnrad eines Hubs unter **Einstellungen** eintragen. Danach gibst du im Pflanzendialog den lateinischen Namen oder einen Teil davon ein, wählst **Benutzerdefiniertes Element hinzufügen** und danach einen der Treffer. Die Werte gelten als kritische Grenzen, gewarnt wird schon davor, mit denselben [Standardabständen wie beim Datenbank-Import](#pflanzendatenbank-importieren). Die Grenzwerte landen mit Quellenangabe in deiner eigenen Artendatei und lassen sich dort ändern.
- **Datenbank importieren:** Rund 5.500 Arten auf einmal, siehe [Pflanzendatenbank importieren](#pflanzendatenbank-importieren).
- **Selbst anlegen:** Über das Zahnrad eines Hubs unter **Art anlegen oder ändern**.

Du kannst das Feld leer lassen und die Art später wählen. Die Pflanze zeigt dann ihre Messwerte, hat aber keine Grenzwerte und warnt nicht. Pflanzen, deren Art nicht mehr bekannt ist, zum Beispiel nach dem Entfernen der Datenbank, stehen unter **Einstellungen → Reparaturen**.

#### Eigene Grenzwerte für eine Pflanze

Steht eine Pflanze an einem besonderen Platz oder verträgt sie mehr als ihre Art, klappst du im Pflanzendialog **Eigene Grenzwerte** auf. Über den Feldern stehen die Grenzen der Art. Jedes ausgefüllte Feld ersetzt eine davon, leere Felder nehmen weiter den Wert der Art. Passt die zweite Grenze derselben Seite nicht mehr dazu, rückt sie mit: Liegt deine Warnung zum Beispiel unter der kritischen Grenze der Art, gilt beides ab deinem Wert. Eigene Grenzen gehen auch ganz ohne Art.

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

Dashboard bearbeiten, **Karte hinzufügen** wählen und nach **Plant Manager Card** suchen. Unter **Pflanzen der Karte** hast du drei Möglichkeiten:

- **Alle Pflanzen eines Hubs:** Die Karte zeigt alles, was in diesem **Hub** ist. Neue, umbenannte, verschobene und gelöschte Pflanzen ändern sich automatisch mit. Neue Karten starten so. Ohne eigene Reihenfolge sind die Pflanzen nach Namen sortiert, neue erscheinen am Ende.
- **Alle Pflanzen eines Raums:** genauso, aber für einen **Raum**, also einen Bereich in Home Assistant, und über alle Hubs hinweg. Es zählt der Bereich des Pflanzengeräts. Ein abweichender Bereich an einer einzelnen Entität spielt keine Rolle. Neben dem Namen steht hier nur der Standort der Pflanze, denn der Raum ist bei allen gleich.
- **Einzeln auswählen:** Du bestimmst Pflanzen und Reihenfolge selbst, auch aus verschiedenen Hubs. Nach der Auswahl eines Geräts füllt die Karte Sensoren, Name und Standort aus.

Das Umschalten verwirft die einzeln ausgewählten Pflanzen nicht.

Bei Hub und Raum steht darunter die Liste der Pflanzen. Alles darin gilt nur für diese Karte:

- Die Pfeile ordnen die Pflanzen: **Nach oben**, **Nach unten**, mit Doppelpfeil **Nach ganz oben** und **Nach ganz unten**.
- Das Auge wechselt zwischen **Pflanze ausblenden** und **Pflanze einblenden**.
- In das Textfeld trägst du einen anderen Namen ein: **Name nur für diese Karte**. Leer gilt der Name der Pflanze, das Gerät wird nicht umbenannt.

Die Symbole erklären sich, wenn du mit der Maus darauf zeigst.

![Karten-Editor](docs/images/editor-de.png)

Bei einer neuen Karte sind alle Schalter an, nur **Farben anpassen** ist aus. Vorhandene Karten behalten bei einem Update ihr Aussehen. In YAML gilt ohne Angabe: `show_title`, `show_header`, `show_images`, `show_location` und `show_arrows` sind an, die übrigen Schalter aus.

| Einstellung | YAML | Bedeutung |
| --- | --- | --- |
| **Kartentitel** | `title` | Überschrift der Karte |
| **Kartentitel anzeigen** | `show_title` | Überschrift ein oder aus |
| **Kopfzeile anzeigen** | `show_header` | Zeile mit den Namen der Messwerte |
| **Bilder anzeigen** | `show_images` | Bild links neben den Werten |
| **Pflanzen ohne bekannte Entitäten ausblenden** | `hide_empty` | blendet einzeln ausgewählte Pflanzen aus, für die es keine Sensoren gibt |
| **Standort anzeigen** | `show_location` | Standort rechts neben dem Namen |
| **Art anzeigen** | `show_species` | lateinischer Name unter dem Pflanzennamen |
| **Prognose für das nächste Gießen anzeigen** | `show_forecast` | Zeile „Gießen in etwa 2 Tagen“ unter den Werten, siehe [Prognose für das nächste Gießen](#prognose-für-das-nächste-gießen) |
| **Anzeigen, wann zuletzt gegossen wurde** | `show_watered` | Zeile „Gegossen vor 3 Tagen“ unter den Werten, siehe [Gegossen und keine Daten](#gegossen-und-keine-daten) |
| **Pfeile anzeigen** | `show_arrows` | Pfeile unter den Messwerten, siehe [Was die Pfeile bedeuten](#was-die-pfeile-bedeuten) |
| **Warnungen als Text anzeigen** | `show_reasons` | dasselbe in Worten unter der Pflanze, siehe [Dringlichkeit](#dringlichkeit) |
| **Nach Dringlichkeit sortieren** | `sort_urgent` | die dringendsten zuerst, siehe [Dringlichkeit](#dringlichkeit) |
| **Messwerte in der Karte** | `hide_values` | je ein Schalter für Feuchtigkeit, Temperatur, Licht, Leitfähigkeit und Batterie. In YAML stehen die ausgeblendeten: `moisture`, `temp`, `light`, `conduct`, `battery`. Ausgeblendete Werte zählen nicht für die Dringlichkeit. Gemessen und gemeldet werden sie weiter. |
| **Licht anzeigen als** | `light_as` | direkt unter dem Schalter für Licht: **Lichtmenge am Tag (mmol/m²)** (`amount`, voreingestellt) oder **Aktuelle Helligkeit (lx)** (`lux`), für alle Pflanzen der Karte. Die Bewertung bleibt gleich, siehe [Licht](#licht). Sensoren, die nicht zum Plant Manager gehören, behalten ihren eigenen Wert. |
| **Pflanzen der Karte**, **Hub** | `hub` | Kennung des Hubs, am einfachsten im Editor wählen |
| **Pflanzen der Karte**, **Raum** | `area` | ID des Bereichs. Ohne `hub` und `area` gilt die Liste `plants`. |
| in der Liste des Hubs oder Raums | `order`, `hidden`, `names` | Geräte-IDs der Pflanzen in deiner Reihenfolge, die der ausgeblendeten und je Geräte-ID ein eigener Name. Sie bleiben gültig, wenn du eine Pflanze umbenennst. |
| **Farben anpassen** | `icon_colors` | eine Farbe je Symbol: `moisture`, `temp`, `light`, `conduct`, `battery`. Beim Einschalten sind Farben vorgeschlagen, die du je Symbol ändern kannst. Ausgeschaltet gilt die Standardfarbe deines Designs. |

#### Dringlichkeit

Pfeile, Warnungen als Text und Sortierung lassen sich unabhängig voneinander ein- und ausschalten.

Mit **Warnungen als Text anzeigen** steht unter jeder auffälligen Pflanze, was ihr fehlt, zum Beispiel „Kritisch: zu trocken, zu dunkel“ in Rot und „Warnung: zu wenig Dünger“ in Orange. Bei der Sortierung siehst du so auch, warum eine Pflanze oben steht.

**Nach Dringlichkeit sortieren** ordnet so:

1. Pflanzen mit kritischen Werten
2. Pflanzen ohne Daten
3. Pflanzen mit Warnungen
4. alle übrigen

Innerhalb einer Stufe entscheidet der wichtigste Wert: Feuchtigkeit, dann Temperatur, Leitfähigkeit, Licht und Batterie. Eine kritisch trockene Pflanze steht also immer über einer, der nur Licht fehlt. Erst wenn der wichtigste Wert gleich ist, zählen die weiteren. Bei Gleichstand gilt die Reihenfolge der Karte. Ausgeblendete Messwerte zählen nicht mit und werden nicht genannt.

Bei einzeln ausgewählten Pflanzen fügt **Pflanze hinzufügen** eine weitere hinzu. Je Pflanze gibt es:

- **Gerät:** die Pflanze aus der Integration. Es füllt die übrigen Felder aus.
- **Feuchtigkeits-Entität**, **Temperatur-Entität**, **Licht-Entität**, **Leitfähigkeits-Entität**, **Batterie-Entität:** überschreiben einzelne Sensoren. Damit zeigt die Karte auch Sensoren, die nicht zum Plant Manager gehören.
- **Name** und **Standort:** eigener Text nur für diese Karte.
- **Eigenes Bild:** gilt nur, solange für die Pflanze keines hochgeladen ist. Leer gilt das Bild der Pflanze.
- Die Pfeile ordnen die Liste wie oben beschrieben, **Entfernen** nimmt eine Pflanze heraus. **Details anzeigen** und **Details ausblenden** klappen eine Pflanze auf und zu, **Alle ausklappen** und **Alle einklappen** die ganze Liste.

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

Alle Pflanzen eines Raums, dringende zuerst und ohne Licht und Batterie:

```yaml
type: custom:pm-plant-card
title: Küche
area: kuche
show_watered: true
sort_urgent: true
hide_values:
  - light
  - battery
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
  moisture: "#4a5cff"
  temp: "#fb0000"
  light: "#e3bd37"
  conduct: "#10b618"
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

## Einstellungen der Integration

Das Zahnrad an einem Hub öffnet dieses Menü:

- **Raum und Labels für alle Pflanzen zuweisen:** siehe [Hubs](#hubs). Als einziger Punkt gilt er nur für diesen Hub.
- **Einstellungen**
  - **Datei mit eigenen Arten:** Speicherort der [Artenprofile](#artenprofile).
  - **Bilderordner:** Ordner für **Vorhandenes Bild**.
  - **Open Plantbook: Client-ID** und **Open Plantbook: Client-Secret:** dein Zugang für die [Artensuche](#2-art-wählen). Er wird beim Speichern geprüft.
- **Art anlegen oder ändern:** Grenzwerte je Messwert eintragen, jeweils zu niedrig, kritisch niedrig, zu hoch und kritisch hoch. Beim Licht gelten die unteren Grenzen für die [Lichtmenge am Tag](#licht) in mmol/m², die oberen für die Helligkeit in lx. Leere Felder werden nicht geprüft.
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
      "light_sum": { "low2": 300, "low1": 400 },
      "light": { "high1": 10000, "high2": 12000 }
    }
  }
}
```

`light_sum` ist die [Lichtmenge am Tag](#licht) in mmol/m², `light` die Helligkeit in lx. Fehlt `light_sum`, wird sie aus `low1` und `low2` oder `min` von `light` umgerechnet.

Profile nur mit `min` und `max` funktionieren auch: Bis 20 % außerhalb gilt der Wert als zu niedrig oder zu hoch, darüber hinaus als kritisch. Für die Batterie gibt es mit `battery_warn` einen Warnwert für alle Pflanzen, ohne Angabe 10 %. Die eigene Datei hat Vorrang vor importierten Arten mit demselben Namen. Sollen nur die importierten gelten, trage unter **Datei mit eigenen Arten** eine andere, noch nicht vorhandene Datei ein, zum Beispiel `/config/plant_manager/meine_arten.json`. Die alte Datei bleibt liegen.

Die eigene Datei liegt unter `/config/plant_manager/custom_profiles.json`, der Pfad ist in den Einstellungen änderbar. [`examples/custom_profiles.json`](examples/custom_profiles.json) zeigt den Aufbau. Ein fehlerhaftes Profil wird ausgelassen und unter **Einstellungen → Reparaturen** gemeldet, alle anderen funktionieren weiter. Ist die ganze Datei nicht lesbar, gelten bis zur Korrektur nur die importierten Arten.

## Pflanzendatenbank importieren

[MiFloraDB](https://github.com/khronimo/MiFloraDB) enthält Grenzwerte für rund 5.500 Arten. Die Daten sind **nicht Teil dieses Repositorys**, du lädst sie selbst:

1. Die Datei [`PlantDB_5335_U0.csv`](https://github.com/khronimo/MiFloraDB/blob/HEAD/PlantDB_5335_U0.csv) auf GitHub öffnen und rechts oben über das Symbol **Download raw file** auf deinem Gerät speichern. Die Datei nicht mit Excel öffnen und neu speichern, das kann die Werte verändern.
2. Bei der Einrichtung **Pflanzendatenbank importieren** wählen. Später geht es unter **Einstellungen → Geräte & Dienste → Plant Manager** über das Zahnrad eines Hubs. Dann die Datei auswählen.
3. Mit **OK** starten. Danach steht dort, wie viele Arten übernommen und welche Zeilen ausgelassen wurden.
4. Beim Anlegen oder Bearbeiten einer Pflanze die Art suchen, zum Beispiel `Monstera`.

Danach stehen die Arten mit ihren lateinischen Namen in der Suche. Die Werte der Datenbank gelten als **kritische** Grenzen. Die Warnung beginnt um einen Abstand früher:

| Messwert | Abstand | Beispiel: Datenbank | Warnung |
| --- | --- | --- | --- |
| Feuchtigkeit | 5 Prozentpunkte | 20 bis 60 % | unter 25 %, über 55 % |
| Temperatur | 2 °C | 10 bis 32 °C | unter 12 °C, über 30 °C |
| Leitfähigkeit | 150 µS/cm | 300 bis 2000 µS/cm | unter 450, über 1850 µS/cm |
| Licht, zu dunkel | 20 % der Grenze | mindestens 3000 mmol/m² am Tag | unter 3600 mmol/m² |
| Licht, zu hell | 20 % der Grenze | höchstens 20000 lx | über 16000 lx |

**Abstand Feuchtigkeit**, **Abstand Leitfähigkeit**, **Abstand Temperatur** und **Abstand Licht** lassen sich beim Import einstellen. Um sie später zu ändern, öffnest du denselben Dialog und lässt das Feld **CSV-Datei** leer. Ist der Bereich einer Art zu schmal dafür, werden sie verkleinert. Fehlerhafte Zeilen werden ausgelassen und nach dem Import genannt. Eigene Arten haben immer Vorrang und werden nicht verändert. Der Import lässt sich im selben Menü wieder entfernen.

Hast du die Datenbank mit 2.0.0b4 oder früher importiert, fehlen die Lichtmengen. Unter **Einstellungen → Reparaturen** steht dann ein Hinweis: Importiere dieselbe Datei noch einmal, Pflanzen und Einstellungen bleiben erhalten.

> [!WARNING]
> MiFloraDB nennt als Lizenz GPL-3.0, beschreibt die Daten aber selbst als Kopie aus der Xiaomi-App. Ob sie frei weitergegeben werden dürfen, ist deshalb unklar. Nutze sie nur für dich.

## Benachrichtigungen

Der Blueprint meldet Pflanzen, deren Werte außerhalb der Grenzen liegen. Neue Pflanzen sind automatisch dabei.

**Er ist schon da:** Beim Start legt die Integration ihn in der Systemsprache von Home Assistant ab, als „Pflanzen-Benachrichtigungen (Plant Manager)“. Wähle ihn in der Liste der Blueprints, um eine Automation daraus zu machen.

[![Blueprints öffnen](https://my.home-assistant.io/badges/blueprints.svg)](https://my.home-assistant.io/redirect/blueprints/)

- Bei einem Update der Integration wird er nach dem Neustart mit aktualisiert. Deine Automationen und ihre Einstellungen bleiben, sie nutzen dann die neue Fassung.
- **Hast du ihn selbst angepasst, bleibt deine Fassung unverändert.** Die aktuelle liegt dann zusätzlich unter `plant_manager/plant_notifications.yaml`. Möchtest du selbst etwas ändern, tu das am besten in einer Kopie mit eigenem Namen.
- Hast du ihn früher von Hand importiert, wird diese Datei an ihrem Platz und in ihrer Sprache aktualisiert. Ein zweites Exemplar entsteht nicht.
- Löschst du ihn, kommt er beim nächsten Start wieder.
- Es zählt die Sprache des Systems und nicht die deines Benutzers. Möchtest du eine andere, importierst du sie von Hand: [Deutsch](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FKallimeister%2Fplant-manager%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant_manager%2Fplant_notifications_de.yaml), [Englisch](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FKallimeister%2Fplant-manager%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant_manager%2Fplant_notifications_en.yaml), [Französisch](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FKallimeister%2Fplant-manager%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant_manager%2Fplant_notifications_fr.yaml), [Italienisch](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FKallimeister%2Fplant-manager%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant_manager%2Fplant_notifications_it.yaml), [Niederländisch](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FKallimeister%2Fplant-manager%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant_manager%2Fplant_notifications_nl.yaml), [Polnisch](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FKallimeister%2Fplant-manager%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant_manager%2Fplant_notifications_pl.yaml), [Portugiesisch (Brasilien)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FKallimeister%2Fplant-manager%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant_manager%2Fplant_notifications_pt-BR.yaml), [Spanisch](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FKallimeister%2Fplant-manager%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant_manager%2Fplant_notifications_es.yaml).

**Einfachster Fall:** einen Empfänger mit Namen und deinem Handy anlegen. Er bekommt täglich um 19 Uhr eine Nachricht mit allen auffälligen Pflanzen.

| Einstellung | Bedeutung |
| --- | --- |
| **Empfänger** | beliebig viele, mit den Feldern aus der nächsten Tabelle |
| **Uhrzeit**, **Wochentage** | wann die tägliche Prüfung läuft |
| **Gewarnt wird bei** | Messwert und Richtung, einzeln wählbar: Feuchtigkeit, Leitfähigkeit, Temperatur und Licht jeweils zu niedrig oder zu hoch, die Batterie nur zu niedrig. Voreingestellt sind Feuchtigkeit und Leitfähigkeit zu niedrig. |
| **Nur kritische Werte melden** | lässt Werte im Warnbereich weg |
| **Messwert und Grenzwert nennen** | bei kritischen Werten, bei allen Meldungen oder nie, zum Beispiel „Monstera: 12 < 15 %“ |
| **Fehlende Messwerte melden** | nennt Pflanzen ohne Wert, zum Beispiel wegen leerer Batterie. Meldet seit 24 Stunden kein Sensor der Pflanze etwas, steht sie mit dem Datum des letzten Werts da. Die tägliche Prüfung macht das einmal je Ausfall (voreingestellt), täglich oder nie. Prüfungen von Hand nennen diese Pflanzen immer, außer bei „Nie“. |
| **Nachricht senden, wenn alles in Ordnung ist** | nur bei Prüfungen von Hand, immer oder nie |
| **Nachrichten trennen** | sonst kommt alles in einer gemeinsamen Nachricht |
| **Getrennt nach** | eine Nachricht je Raum oder je Hub |
| **Höchstzahl an Zeilen** | so viele Zeilen zeigt das Handy an, voreingestellt sind 10, siehe [Lange Nachrichten](#lange-nachrichten). Mit 0 wird nie gekürzt. |
| **Titel**, **Datumsformat** | `{area}` steht für den Raum oder Hub, `{date}` für das Datum |
| **Statt Raum oder Hub in einer gemeinsamen Nachricht**, **Pflanzen ohne Raum** | Bezeichnungen, wenn es keinen Raum gibt |
| **Anzahl statt Namen** | Text, wenn für die Namen kein Platz ist. `{count}` steht für die Anzahl. |
| **Kritisch zu niedrig**, **Niedrig**, **Kritisch zu hoch**, **Hoch**, **Kein Messwert**, **Alles in Ordnung** | Texte der Nachricht |

| Feld je Empfänger | Bedeutung |
| --- | --- |
| **Name** | frei wählbar |
| **Geräte (Benachrichtigungs-Entitäten)** | zum Beispiel ein Handy mit der Companion App |
| **Oder eine Aktion** | zum Beispiel `notify.familie`. Die Aktion muss es geben, sonst bricht der Lauf dort ab. |
| **Nur Pflanzen aus diesem Hub**, **Weiterer Hub**, **Noch ein Hub** | bis zu drei Hubs |
| **Nur Pflanzen aus diesen Räumen** | nach dem Bereich des Pflanzengeräts. Sind auch Hubs gewählt, zählt jede Pflanze, die in einem davon ist. Ohne Hub und Raum kommen alle Pflanzen. |
| **Täglich trotzdem alle Pflanzen melden** | die Auswahl gilt dann nur für die Prüfung von Hand mit **Meine Pflanzen** |
| **Person** | nur für [Prüfungen von Hand](#prüfung-von-hand-mit-buttons-auf-dem-dashboard) nötig: Sie sagt, wem die Meldung gehört, wenn du einen Button drückst |

**Licht** meldet die tägliche Prüfung nur, wenn sich die Bewertung seit der letzten geändert hat, denn sie bleibt oft wochenlang gleich. Prüfungen von Hand nennen es immer.

#### Lange Nachrichten

Handys zeigen lange Benachrichtigungen nicht vollständig an. Android begrenzt die Höhe einer aufgeklappten Benachrichtigung, wie viel Text hineinpasst, hängt also von Gerät und Schriftgröße ab. Auf einem Pixel 8 Pro sind es 10 Zeilen, das ist die Voreinstellung. Der Blueprint kürzt deshalb selbst, jede Warnart für sich und nur so weit wie nötig:

1. mit Namen und Messwerten: „Kritisch niedrig: Efeu: 4 < 15 %, Monstera: 12 < 15 %“
2. nur mit Namen: „Kritisch niedrig: Efeu, Monstera“
3. nur mit der Anzahl: „Kritisch niedrig: 9 Pflanzen“

Der Platz geht zuerst an die Namen, danach an die Messwerte, jeweils in dieser Reihenfolge: kritische Werte, Warnungen, Pflanzen ohne Messwert, zuletzt Licht. Innerhalb davon kommt Feuchtigkeit zuerst. Keine Warnart fällt ganz weg. Gibt es mehr davon als erlaubte Zeilen, wird die Nachricht deshalb länger.

Gerechnet wird mit knapp 40 Zeichen je Zeile. Wird bei dir trotzdem etwas abgeschnitten, zum Beispiel wegen einer großen Schrift, trage eine kleinere **Höchstzahl an Zeilen** ein. Zeigt dein Gerät mehr an, eine größere.

### Prüfung von Hand mit Buttons auf dem Dashboard

Die Aktion **Pflanzen prüfen** (`plant_manager.check_plants`) schickt dir sofort eine Nachricht. Nur wer den Button drückt, bekommt sie. Im Feld **Pflanzen** wählst du:

- **Alle Pflanzen:** alle Pflanzen aus allen Hubs.
- **Meine Pflanzen:** nur die aus deinen Hubs und Räumen, so wie sie bei dir als Empfänger eingetragen sind.

![Zwei Buttons: Alle Pflanzen prüfen und Meine Pflanzen](docs/images/buttons-de.png)

**Vorher:** In der Automation aus dem Blueprint muss es einen Empfänger für dich geben, bei dem als **Person** deine Person eingetragen ist. Diese Person muss unter **Einstellungen → Personen** mit deinem Benutzer verbunden sein.

**Beide Buttons zum Kopieren:**

1. Dashboard öffnen, oben rechts auf den Stift und dann auf **Karte hinzufügen**.
2. Im Reiter **Nach Karte** ganz unten **Manuell** wählen, den Inhalt durch dieses Beispiel ersetzen und speichern.

```yaml
type: horizontal-stack
cards:
  - type: button
    name: Alle Pflanzen prüfen
    icon: mdi:flower
    icon_height: 32px
    tap_action:
      action: perform-action
      perform_action: plant_manager.check_plants
      data:
        plants: all
  - type: button
    name: Meine Pflanzen
    icon: mdi:flower-outline
    icon_height: 32px
    tap_action:
      action: perform-action
      perform_action: plant_manager.check_plants
      data:
        plants: mine
```

**Oder einzeln zusammenklicken:**

1. **Karte hinzufügen** und im Reiter **Nach Karte** die Karte **Button** wählen. Die Entität bleibt leer.
2. **Name** und **Symbol** eintragen, zum Beispiel `mdi:flower`.
3. Unter **Interaktionen → Bei Antippen** die Option **Aktion ausführen** wählen, dann die Aktion **Plant Manager: Pflanzen prüfen** und bei **Pflanzen** alle oder meine.

Genauso geht es mit jeder anderen Karte, die beim Antippen eine Aktion ausführen kann.

**Es kommt nichts an?** Fehlt die Automation oder ist sie ausgeschaltet, sagt das eine Meldung am unteren Rand. Kommt weder diese noch eine Nachricht, fehlt beim Empfänger meist die Person, oder unter **Nachricht senden, wenn alles in Ordnung ist** steht „Nie“.

<details>
<summary>In Skripten und Automationen</summary>

Die Aktion braucht einen Benutzer, der sie startet. In Automationen löst du stattdessen das Ereignis `plant_manager_check` aus. Ohne weitere Angaben geht die Meldung dann an alle Empfänger wie bei der täglichen Prüfung:

```yaml
actions:
  - event: plant_manager_check
```

Skripte, die das Ereignis mit `scope: mine` oder `scope: all` auslösen, funktionieren weiter und tun dasselbe wie die Aktion:

```yaml
actions:
  - event: plant_manager_check
    event_data:
      scope: mine
```
</details>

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

Alle Sprachen sind mit KI erstellt und nicht von Muttersprachlern geprüft. Neue Sprachen und Korrekturen kommen über GitHub:

- **Ohne Git-Kenntnisse:** [Issue mit Vorlage öffnen](https://github.com/Kallimeister/plant-manager/issues/new?template=translation.yml) und die Texte dort einfügen.
- **Als Pull Request:** so wie hier beschrieben.

1. In [`languages.json`](languages.json) den Block `en` kopieren, nach dem Sprachkürzel benennen (zum Beispiel `sv`) und die Texte übersetzen. Fehlende Texte erscheinen auf Englisch. Die Bezeichnungen der Grenzwerte stehen einmal im Block `limits`. Mit `also` gelten die Texte für weitere Kürzel, zum Beispiel `pt` bei `pt-BR`.
2. `npm install` und `npm run build` ausführen. Das schreibt die Karte, den Blueprint der Sprache und die Dateien unter `translations/`, die Home Assistant verlangt.
3. Einen Pull Request gegen den Branch `beta` öffnen.

## Entwicklung

| Pfad | Inhalt |
| --- | --- |
| `custom_components/plant_manager/` | Integration, mit der gebauten Karte in `www/` und den gebauten Blueprints in `blueprints/` |
| `src/` | Quellcode der Karte |
| `src/blueprint.yaml` | Vorlage der Blueprints |
| `languages.json` | alle Texte von Integration, Karte, Editor und Blueprint |
| `blueprints/`, `examples/` | dieselben Blueprints zum Import von Hand und Beispiel für Artenprofile |

`npm run build` erzeugt die generierten Dateien, `npm run check` prüft Version, Changelog, generierte Dateien und Anleitungen. `sh scripts/test.sh` testet Dialoge, Bewertung und Blueprint. Dafür ist Python 3.14 nötig, installiert wird eine Testfassung von Home Assistant, am besten in einer virtuellen Umgebung. Jeder Blueprint enthält eine Prüfsumme über seinen Inhalt, daran erkennt die Integration von Hand geänderte Fassungen. Zu jeder Änderung an einer Funktion gehören beide READMEs und das Changelog. Die Prüfung schlägt fehl, wenn eine Einstellung aus der Oberfläche in einem README fehlt, und GitHub weist auf Änderungen am Code ohne Änderung an README und Changelog hin. Die Versionsnummer steht nur in `manifest.json` und folgt [Semantic Versioning](https://semver.org/lang/de/).

### Releases

Versionsnummern bestehen aus drei Zahlen, zum Beispiel `2.1.3`: Die erste steigt bei einer kompletten Überarbeitung, die zweite bei neuen Funktionen, die dritte bei reinen Fehlerbehebungen. Betas hängen `b1`, `b2` und so weiter an.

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

**Arten** sind nicht enthalten. Die Werte in den Beispielen sind mit KI geschätzt und keine Messreihen.

**Licht:** Der Faktor zwischen Lux und Photonen stammt aus der Anleitung von [Olen/homeassistant-plant](https://github.com/Olen/homeassistant-plant/blob/main/DLI.md). Die Lichtmengen in MiFloraDB und Open Plantbook tragen nur die Einheit mmol. Dass sie je Quadratmeter und Tag gelten, ist nirgends offiziell beschrieben, passt aber zu den Größenordnungen ([Diskussion](https://github.com/Olen/homeassistant-plant/issues/52)).

**Open Plantbook:** Werte von [Open Plantbook](https://open.plantbook.io) sind nicht Teil dieses Repositorys. Sie werden nur mit deinem eigenen Zugang abgefragt und in deiner eigenen Datei gespeichert, dort mit Quellenangabe. Eine Lizenz für die Daten haben wir auf der Seite nicht gefunden. Kläre deshalb die Bedingungen, bevor du übernommene Werte weitergibst.

**Bewusst nicht enthalten** sind Werte aus der Datenbank der Xiaomi-App Flower Care und Kopien davon wie [MiFloraDB](https://github.com/khronimo/MiFloraDB), weil die Rechte daran nicht geklärt sind. Du kannst eine selbst geladene Datei [importieren](#pflanzendatenbank-importieren), sie bleibt in deinem Home Assistant.

## Hilfe und Lizenz

Probleme bitte als [Issue](https://github.com/Kallimeister/plant-manager/issues) melden. Lizenz: [MIT](LICENSE).
