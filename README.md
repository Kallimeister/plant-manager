# Plant Manager for Home Assistant

🇩🇪 [Deutsche Anleitung](README.de.md)

Turn your plant sensors into plants: Plant Manager combines the readings of a sensor (for example Xiaomi Flower Care / MiFlora) into one device per plant, compares them with limits for the species and shows everything on one dashboard card.

> [!IMPORTANT]
> **Everything in this repository was generated with AI**: code, documentation, translations, species limits and the plant pictures. It comes without warranty. Please check the limits against a source you trust before you rely on them.

![Card with four demo plants](docs/images/card-en.png)

> [!TIP]
> **Import a plant database first.** Only 22 species are built in. With the free file of MiFloraDB you get about 5,500 more, then you hardly ever have to enter limits yourself. Download it once and import it after creating the first hub: [step by step](#import-a-plant-database).

## What you get

- **Integration `plant_manager`**: one device per plant with moisture, temperature, light, conductivity and battery. Limits come from the species.
- **Dashboard card `custom:pm-plant-card`**: shows selected plants or automatically all plants of a hub. It ships with the integration and loads automatically. Visual editor included.
- **Hubs** group plants, for example by room. Plants can be moved between them.
- **Blueprint**: notification about plants outside their limits, daily or by hand.
- **Sensor suggestions**: plant sensors that are already in Home Assistant appear under "Discovered" until they belong to a plant.
- **Pictures** are uploaded right in the dialog.
- **22 species** are built in. Get more from [Open Plantbook](https://open.plantbook.io), import them from a database you download yourself, or add your own.
- German and English, further languages can be added in [one file](languages.json).

<!-- ha-marketplace:exclude-start -->
## Installation

### With the Marketplace

There are two steps: the first button downloads the files, the second one sets up the integration.

**Step 1: Download.** Open the repository in the Marketplace and download it, then restart Home Assistant. The Marketplace needs a connected GitHub account for repositories that are not in its catalog.

[![Step 1: Open this repository in the Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Kallimeister&repository=plant-manager&category=integration)

**Step 2: Set up, only after the restart.** Add the integration, then reload your browser once, so the card is available.

[![Step 2: Add the Plant Manager integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=plant_manager)

If the first button does not work: **Settings → Marketplace → Add from link**, enter `https://github.com/Kallimeister/plant-manager` and choose the type **Integration**.

### Test beta versions

New versions are first published as a beta, for example `2.1.0b1`. They are only offered if you switch them on: open the repository in the Marketplace and choose **Include pre-releases** in the menu with the three dots. Betas then arrive like normal updates. With **Exclude pre-releases** in the same menu you only get stable versions again, starting with the next one. Create a backup before you install a beta.

### Manually

1. Download `plant_manager.zip` from the [latest release](https://github.com/Kallimeister/plant-manager/releases/latest) and unpack it to `/config/custom_components/plant_manager/`.
2. Restart Home Assistant.
3. Add **Plant Manager** under **Settings → Devices & services → Add integration**.

The integration needs Home Assistant 2026.12 or later. It was tested with 2026.12.4.
<!-- ha-marketplace:exclude-end -->

## Set up plants

### Hubs

A hub is a group of plants inside the integration, for example a room. You name the first one during setup. A single hub is enough, more are optional and handy if a card should show all plants of a room.

- **Create:** with **Add hub** under **Settings → Devices & services → Plant Manager**, or while adding a plant with **Create a new hub**. Each name can be used once.
- **Rename or delete:** in the three-dot menu of the hub. Deleting it also removes all its plants.
- **Move a plant:** see [Edit, move and delete a plant](#5-edit-move-and-delete-a-plant).

The hub is independent of the area in Home Assistant. Notifications use the area of the plant device.

### 1. Add a plant

Open **Settings → Devices & services → Plant Manager**. There are two ways:

- **Accept a suggestion:** sensor devices that measure moisture and conductivity and do not belong to a plant yet are listed under **Discovered**. **Add** turns one into a plant. The hub that has the same name as the area of the sensor is preselected. If there is no hub yet, **Create a new hub …** is preselected and the next step asks for its name. After the first hub is created, the suggestions appear one after another within a few seconds. If you do not want that, hide the suggestion for good with **Ignore** under **Devices & services**.
- **Add plant:** pick a sensor device to get suggestions for name, location and sensors, or leave it empty and enter everything manually.

![Overview with one suggestion and four plants](docs/images/plants-en.png)

Every plant has these fields:

| Field | Meaning |
| --- | --- |
| **Hub** | Hub of the plant. **Create a new hub** then asks for the **Name of the hub**. |
| **Sensor device** | only when adding by hand: fills in name, location and sensors |
| **Name** | name of the device and its entities. Name only the plant, for example "Pothos left", and set the room as the area of the device. Home Assistant [combines area and name itself](https://www.home-assistant.io/docs/configuration/customizing-devices/). The entity IDs are created once from this name, for example `sensor.pothos_left_moisture`, and stay the same when you rename the plant. |
| **Species (Latin name)** | sets the limits, see [Choose the species](#2-choose-the-species) |
| **Picture** or **Existing picture** | optional, see [Upload a picture](#3-upload-a-picture-optional) |
| **Location** | exact spot in the room, for example "Shelf left". The card shows it to the right of the name. |
| **Soil moisture sensor**, **Conductivity sensor**, **Temperature sensor**, **Light sensor**, **Battery sensor** | the entities with the readings. All are optional, number helpers work as well. |

If a source is renamed in Home Assistant, the plant follows automatically.

Each plant then is a device with five sensors: moisture, conductivity, temperature, light and battery. Home Assistant keeps their history and long-term statistics. You can use the attributes `species`, `species_origin` (`own`, `imported` or `built_in`), `location_note`, `image_path`, `limits`, `chevron_level` and `source_entity` in automations.

### 2. Choose the species

Species are listed by their Latin name. Type to filter the list.

![Search in the species list](docs/images/search-en.png)

If a species is missing, you have three options:

- **Open Plantbook:** register for free at [open.plantbook.io](https://open.plantbook.io), then enter client ID and client secret in Plant Manager with the gear icon of a hub under **Settings**. In the plant dialog, type the Latin name or a part of it, choose **Add custom item** and then pick one of the matches. The values become the critical limits and the warning starts earlier, with the same [default margins as for the database import](#import-a-plant-database). The limits are saved in your own species file together with their source and can be changed there.
- **Import a database:** about 5,500 species at once, see [Import a plant database](#import-a-plant-database).
- **Add your own:** with the gear icon of a hub under **Add or change a species**.

### 3. Upload a picture (optional)

![Plant dialog with picture upload](docs/images/plant-en.png)

In the field **Picture**, choose **Upload picture** or drop a file. The field then shows the picture in the format of the card, a square. Move it with the mouse or a finger and enlarge it with the slider. **Upload another picture** replaces it, **Discard new picture** brings back the previous one. When you edit a plant, the field shows its current picture, which you can also crop.

The whole picture is kept. When you edit the plant, you can choose a different part at any time, also a larger one. If you crop a picture from your own folder, the part is saved as a copy and your file stays as it is. Pictures cropped with 2.0.0b3 only contain the part chosen back then.

If the field is missing, the app or the browser still shows an older version of the page, for example right after an update. A step with a note and the standard upload field of Home Assistant follows, without cropping. Close the app completely and open it again, or reload the page in the browser, to get the field back.

The picture is scaled down to at most 2048 pixels, a cropped part to 1024, and saved without metadata, so also without the place where it was taken. It is stored in the image storage of Home Assistant, which also holds the pictures of persons, and is part of your backup. If you replace or delete the plant or its picture, the integration removes the uploaded picture. The same applies if you cancel the dialog. It never touches other pictures.

> [!NOTE]
> Home Assistant serves uploaded pictures without a login. They are protected by a random address that cannot be guessed. Anyone who knows the address can open the picture.

Files in `/config/www/plant-pictures/` can still be selected as **Existing picture**, and you can enter a path of your own. The folder can be changed in the [settings](#settings-of-the-integration). If you clear the field, the plant has no picture.

### 4. Add the card

Edit your dashboard, select **Add card** and look for **Plant Manager Card**. Under **Plants on the card** you have two options:

- **All plants of a hub:** the card shows everything in this **hub**. New, renamed, moved and deleted plants change along automatically. New cards start this way. In the list below you arrange the plants with **Move up** and **Move down**, the eye switches between **Hide plant** and **Show plant**. Both only apply to this card. Without an order of your own the plants are sorted by name, new ones appear at the end.
- **Select one by one:** you choose plants and order yourself, also from different hubs. After you pick a device, the card fills in sensors, name and location.

Switching between them does not discard the plants you selected one by one.

![Card editor](docs/images/editor-en.png)

| Setting | YAML | Meaning |
| --- | --- | --- |
| **Card title** | `title` | heading of the card |
| **Show title** | `show_title` | heading on or off |
| **Show header** | `show_header` | row with the names of the readings |
| **Show images** | `show_images` | picture to the left of the values |
| **Hide plants with no known entities** | `hide_empty` | hides plants selected one by one that have no sensors |
| **Show location** | `show_location` | location to the right of the name |
| **Show species** | `show_species` | Latin name below the plant name, switched on for new cards |
| **Plants on the card**, **Hub** | `hub` | ID of the hub, easiest to choose in the editor. Without `hub` the list `plants` applies. |
| in the list of the hub | `order`, `hidden` | device IDs of the plants in the order you chose, and of the hidden ones. They stay valid when you rename a plant. |
| **Customize colors** | `icon_colors` | one color per icon: `moisture`, `temp`, `light`, `conduct`, `battery`. Switched off, the standard color of your theme applies. |

For plants selected one by one, **Add plant** adds another one. Each plant has:

- **Device:** the plant from the integration. It fills in the other fields.
- **Moisture entity**, **Temperature entity**, **Light entity**, **Conductivity entity**, **Battery entity:** override single sensors. This way the card can also show sensors that do not belong to Plant Manager.
- **Name** and **Location:** own text for this card only.
- **Own picture:** only applies as long as none is uploaded for the plant. If empty, the picture of the plant is used.
- The icons **Move up**, **Move down** and **Remove** arrange the list. **Show details** and **Hide details** open and close one plant, **Expand all** and **Collapse all** the whole list.

A click on a value opens its history. The language follows your Home Assistant profile.

<details>
<summary>YAML examples</summary>

All plants of a hub:

```yaml
type: custom:pm-plant-card
title: Living room
show_species: true
hub: 01ABCDEFGHJKMNPQRSTVWXYZ00
```

Single plants:

```yaml
type: custom:pm-plant-card
title: My plants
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
    location: Living room
    image: /local/plant-pictures/monstera.png
    moisture: sensor.monstera_moisture
    temp: sensor.monstera_temp
    light: sensor.monstera_light
    conduct: sensor.monstera_conduct
    battery: sensor.monstera_battery
```

Instead of the single sensors you can set `entity: sensor.monstera_moisture`. The card then finds the others by their ending.
</details>

### 5. Edit, move and delete a plant

Under **Settings → Devices & services → Plant Manager** each plant is its own entry:

- **Edit:** gear icon of the plant.
- **Move:** gear icon of the plant, choose another one in the field **Hub** or **Create a new hub**. Entity IDs, history, long-term statistics, area, labels, own names and the picture are kept, cards and automations keep working. The plants of both hubs are unavailable for a moment.
- **Delete:** three-dot menu of the plant. Its sensor is then suggested again under **Discovered**.

## What the arrows mean

| Arrow | Meaning | Limit |
| --- | --- | --- |
| one down, orange | low | below `low1` |
| two down, red | critically low | below `low2` |
| one up, orange | high | above `high1` |
| two up, red | critically high | above `high2` |

Automations can use the attribute `chevron_level` of each sensor: `-2`, `-1`, `0`, `1` or `2`.

## Settings of the integration

The gear icon of a hub opens this menu:

- **Settings**
  - **File of custom species:** location of the [species profiles](#species-profiles).
  - **Picture folder:** folder for **Existing picture**.
  - **Open Plantbook: client ID** and **Open Plantbook: client secret:** your access for the [species search](#2-choose-the-species). It is checked when you save.
- **Add or change a species:** enter limits per reading, each with too low, critically low, too high and critically high. Empty fields are not checked.
- **Import plant database:** see [below](#import-a-plant-database).
- **Remove imported database:** appears after an import. Plants with an imported species keep their readings but no longer have limits.

Species and settings apply to all hubs, no matter in which hub you enter them.

## Species profiles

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

Profiles with only `min` and `max` also work: up to 20 % outside counts as low or high, more as critical. For the battery there is one warning value for all plants, `battery_warn`. Your own file wins over imported and built-in species with the same name. To use only the imported ones, enter another file that does not exist yet, for example `/config/plant_manager/my_species.json`, under **File of custom species**. The old file stays where it is.

Your own file is `/config/plant_manager/custom_profiles.json`, the path can be changed in the settings. [`examples/custom_profiles.json`](examples/custom_profiles.json) shows the format. A faulty profile is skipped and reported under **Settings → Repairs**, all others keep working. If the whole file is not readable, only the built-in species are available until it is corrected.

## Import a plant database

[MiFloraDB](https://github.com/khronimo/MiFloraDB) has limits for about 5,500 species. The data is **not part of this repository**, you download it yourself:

1. Open the file [`PlantDB_5335_U0.csv`](https://github.com/khronimo/MiFloraDB/blob/HEAD/PlantDB_5335_U0.csv) on GitHub and save it to your device with the **Download raw file** icon at the top right. Do not open and save it with Excel, this can change the values.
2. Under **Settings → Devices & services → Plant Manager**, open the gear icon of a hub, choose **Import plant database** and select the file.
3. Start with **Submit**. You then see how many species were imported and which rows were skipped.
4. When you add or edit a plant, search for the species, for example `Monstera`.

The species are then listed by their Latin names. The values of the database are used as **critical** limits. The warning starts earlier by a margin:

| Value | Margin | Example: database | Warning |
| --- | --- | --- | --- |
| Moisture | 5 percentage points | 20 to 60 % | below 25 %, above 55 % |
| Temperature | 2 °C | 10 to 32 °C | below 12 °C, above 30 °C |
| Conductivity | 150 µS/cm | 300 to 2000 µS/cm | below 450, above 1850 µS/cm |
| Light | 20 % of the limit | 1000 to 20000 lx | below 1200, above 16000 lx |

**Margin for moisture**, **Margin for conductivity**, **Margin for temperature** and **Margin for light** can be set during the import. To change them later, open the same dialog and leave the field **CSV file** empty. If the range of a species is too narrow, they are reduced. Faulty rows are skipped and listed after the import. Your own species always take precedence and are never changed. The import can be removed in the same menu.

> [!WARNING]
> MiFloraDB names GPL-3.0 as its license, but describes the data as copied from the Xiaomi app. Whether it may be passed on freely is therefore unclear. Use it for yourself only.

## Notifications

[![Import the blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FKallimeister%2Fplant-manager%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant_manager%2Fplant_notifications_en.yaml)

The blueprint reports plants with values outside their limits. New plants are included automatically. It is also available [in German](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FKallimeister%2Fplant-manager%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant_manager%2Fplant_notifications_de.yaml) with the same settings.

**Simplest case:** add one recipient with a name and your phone. It gets a message with all affected plants every day at 7 pm.

| Setting | Meaning |
| --- | --- |
| **Recipients** | as many as you like, with the fields of the next table |
| **Time**, **Weekdays** | when the daily check runs |
| **Values** | moisture, conductivity, temperature, light, battery. The default is the first two. |
| **Limits** | too low, too high or both. The default is too low. |
| **Report critical values only** | leaves out values in the warning range |
| **Show value and limit** | for critical values, for all reports or never, for example "Monstera: 12 < 15 %" |
| **Report missing values** | lists plants without a value, for example because of an empty battery |
| **Send a message if everything is fine** | only for checks by hand, always or never |
| **One message per area** | otherwise everything comes in one message |
| **Title**, **Date format** | `{area}` stands for the area, `{date}` for the date |
| **Instead of the area in a combined message**, **Plants without an area** | labels if there is no area |
| **Critically low**, **Low**, **Critically high**, **High**, **No value**, **Everything is fine** | texts of the message |

| Field per recipient | Meaning |
| --- | --- |
| **Name** | any name |
| **Devices (notify entities)** | for example a phone with the Companion app |
| **Or an action** | for example `notify.family`. The action has to exist, otherwise the run stops there. |
| **Own areas** | based on the area of the plant device. Without areas a recipient gets all plants, including those without an area. |
| **Still report all areas every day** | the own areas then only apply to checks by hand with `scope: mine` |
| **Person** | only needed for checks by hand with `scope` |

**Check by hand:** fire this event, for example with a script on your dashboard. Without `scope` everybody is notified as in the daily check. With `scope: mine` or `scope: all` only the person who starts the script is notified: `mine` reports their own areas, `all` reports every area. This needs the person to be set for the recipient.

```yaml
actions:
  - event: plant_manager_check
    event_data:
      scope: mine
```

## Coming from Plant Card 1.0.0

This repository is the successor of the dashboard card [Plant Card](https://github.com/Kallimeister/plant-card) (`custom:plant-card`). You do not have to switch, the old card stays as it is. Both can be installed at the same time, because their cards have different names.

To switch, install Plant Manager as described above, add your plants and add the card `custom:pm-plant-card` to your dashboard. When no dashboard uses the old card any more, uninstall Plant Card in the Marketplace. Settings of the old card are not taken over.

## Update from 0.2.3

Version 0.2.3, which was copied by hand, is converted on the first start: each plant becomes its own entry. Entity IDs, history, areas, labels and your own names are kept.

1. Create a backup first.
2. Remove the dashboard resource of the old card. Your dashboards stay as they are.
3. Download the repository as type **Integration** in the Marketplace, it replaces the folder `/config/custom_components/plant_manager/`. Do **not** delete the integration before.
4. Restart Home Assistant and reload the browser.

The display names of the sensors change to the language of Home Assistant unless you set your own. Long-term statistics start with the update, Home Assistant does not add older values. Going back to 0.2.3 is possible, but plants and changes made with 2.0.0 are then missing.

## Add a language

1. Copy the block `en` in [`languages.json`](languages.json), name it after the language code (for example `fr`) and translate the texts. Missing texts appear in English.
2. Run `npm install` and `npm run build`. This writes the card and the files Home Assistant expects under `translations/`, and the blueprint of the language.
3. Open a pull request.

## Development

| Path | Content |
| --- | --- |
| `custom_components/plant_manager/` | integration, including the built card in `www/` |
| `src/` | source of the card |
| `src/blueprint.yaml` | template of the blueprints |
| `languages.json` | all texts of the integration, the card, the editor and the blueprint |
| `blueprints/`, `examples/` | built blueprints and an example of species profiles |

`npm run build` creates the generated files, `npm run check` verifies version, changelog, generated files and instructions. `sh scripts/test.sh` tests the dialogs, also without any hub. It needs Python 3.14 and installs a test version of Home Assistant, best used in a virtual environment. Every change of a feature includes both READMEs and the changelog. The check fails if a setting of the user interface is missing in a README, and GitHub points out code changes without a change of README and changelog. The version number is only kept in `manifest.json` and follows [Semantic Versioning](https://semver.org/).

### Releases

| Branch | Content | Version | Release on GitHub |
| --- | --- | --- | --- |
| `beta` | new changes for testing | `2.1.0b1`, `2.1.0b2` | pre-release |
| `main` | latest stable state | `2.1.0` | latest release |

1. Collect changes on `beta` and add them to the changelog in a section for the next beta, for example `2.1.0b2`, with `unreleased` instead of a date. It only lists what is new since the version before.
2. Set the beta number in `manifest.json` and the date in the changelog, run `npm run build` and push. Under **Actions → Release → Run workflow**, choose the branch `beta`.
3. Once the beta works well: remove the `b1` in `manifest.json`, add a section to the changelog that combines all changes since the last stable release, build and merge `beta` into `main`. Run **Release** on `main`.

The workflow checks everything, uses the changelog section of the version as release notes, rejects a beta section that repeats older entries and refuses a version that does not match the branch.

## Sources and licenses

**This repository** is licensed under [MIT](LICENSE). Plant pictures and icon were drawn for this project with AI and not taken from the web.

**Built-in species:** the limits are estimates made with AI, not measurements. For these species it is documented which pages were used as orientation:

| Species | Pages used |
| --- | --- |
| *Crassula ovata* | Harvest to Table, Gartenjournal, Plantura, Grüne Schule (University of Vienna), Soltech |
| *Pilosocereus pachycladus* | British Cactus & Succulent Society, Royal Horticultural Society, Mountain Crest Gardens |
| *Rhaphidophora tetrasperma* | leafyplace.com, epicgardening.com |

For the other species the origin of the single values is not documented.

**Open Plantbook:** values from [Open Plantbook](https://open.plantbook.io) are not part of this repository. They are only requested with your own access and saved in your own file, together with their source. We did not find a license for the data on the site, so check the terms before you pass on values taken from there.

**Left out on purpose:** values from the database of the Xiaomi app Flower Care and copies of it such as [MiFloraDB](https://github.com/khronimo/MiFloraDB), because the rights to them are not clear. You can [import](#import-a-plant-database) a file you downloaded yourself, it stays in your Home Assistant.

## Support and license

Please report problems as an [issue](https://github.com/Kallimeister/plant-manager/issues). License: [MIT](LICENSE).
