# Plant Manager for Home Assistant

🇩🇪 [Deutsche Anleitung](README.de.md)

Turn your plant sensors into plants: Plant Manager combines the readings of a sensor (for example Xiaomi Flower Care / MiFlora) into one device per plant, compares them with limits for the species and shows everything on one dashboard card.

> [!IMPORTANT]
> **Everything in this repository was generated with AI**: code, documentation, translations, example values and the plant pictures. It comes without warranty. Please check limits against a source you trust before you rely on them.

![Card with four demo plants](docs/images/card-en.png)

> [!TIP]
> **Get plant species first.** Plant Manager does not bring any species itself, the list is empty at the beginning. There are two ways, which can also be combined:
>
> 1. **Import a database:** download the free file of MiFloraDB with about 5,500 species once and import it right during setup, [step by step](#import-a-plant-database).
> 2. **Open Plantbook:** search single species [right in the plant dialog](#2-choose-the-species) with a free account.
>
> The setup asks for this before you create the first hub.

## What you get

- **Arrows show at a glance what a plant is missing:** too low, too high or critical, for every reading, see [What the arrows mean](#what-the-arrows-mean). For light, the amount of a whole day counts, not the value of the moment.
- **Integration `plant_manager`**: one device per plant with moisture, temperature, light, conductivity and battery. Limits come from the species.
- **Dashboard card `custom:pm-plant-card`**: shows selected plants or automatically all plants of a hub or room. It ships with the integration and loads automatically. Visual editor included.
- **Hubs** group plants, for example by room. Plants can be moved between them, and every hub counts how many plants need water.
- **Watering** is recognized by the rise in soil moisture, and the integration estimates [when it is needed next](#forecast-for-the-next-watering). Sensors that stopped reporting are noticed.
- **Blueprint**: notification about plants outside their limits, daily or on request [with a button on your dashboard](#check-by-hand-with-buttons-on-the-dashboard). The integration puts it in place itself, in your language.
- **Sensor suggestions**: plant sensors that are already in Home Assistant appear under "Discovered" until they belong to a plant.
- **Pictures** are uploaded right in the dialog.
- **Species** come from the database [MiFloraDB](https://github.com/khronimo/MiFloraDB) with about 5,500 species, which you download once and [import](#import-a-plant-database), or one by one from [Open Plantbook](https://open.plantbook.io). You can also add your own. Single plants can also have their own limits.
- **Languages:** Dutch, English, French, German, Italian, Polish, Portuguese (Brazil) and Spanish. All texts were created by machine, including the German and English ones. You can [suggest new languages and corrections on GitHub](#add-a-language).

## What the arrows mean

| Arrow | Meaning | Limit |
| --- | --- | --- |
| one down, orange | low | below `low1` |
| two down, red | critically low | below `low2` |
| one up, orange | high | above `high1` |
| two up, red | critically high | above `high2` |

Automations can use the attribute `chevron_level` of each sensor: `-2`, `-1`, `0`, `1` or `2`. The names of the limits come from the [species profiles](#species-profiles).

### Light

The light value of the moment says little: at night it is always dark, at noon nearly always bright. The rating therefore works like this:

- **Too dark** depends on the **amount of light per day** in mmol/m², averaged over the last 7 full days. Single gloomy days hardly change the rating. After adding a plant it takes at least 3 full days with readings. Until then there is no arrow and the card shows a dash instead of the amount. If the sensor already had statistics in Home Assistant, they count.
- **Too bright** depends on the **brightest hour** of the last 24 hours in lx.
- **Base value:** many sensors report light even in the dark. The time of day that is darkest on average counts as the base value and is subtracted from the amount of light, so the night does not count. If a lamp is on around the clock, its light is therefore not counted either.
- **Conversion:** 1 lx equals 0.0185 µmol/m² per second, which applies to sunlight. It is different for LED grow lights.
- **Where the limit comes from:** the amount per day is always what is measured. It is compared with the lowest amount per day of the species in mmol/m², which MiFloraDB already contains.
- **Species without an amount per day:** if a species only has a lowest lux value, it is unknown for how long per day it should be reached. As an approximation, 1 lx then counts as 1 mmol/m² per day, so at least 1000 lx become at least 1000 mmol/m². This fits MiFloraDB: about 5,500 species there have both values, their ratio has a median of 1.0 and is between about 0.7 and 1.5 for 80 % of the species.

The card shows the amount of light per day. With the setting **Show light as** it shows the current brightness in lx instead. This does not change the arrow or the notifications. Point at the number with the mouse to see the amount, the limit and the number of days in both cases. If the arrow says "too bright", you see the brightest hour. In winter many houseplants are too dark by these values, even at the window.

The calculation uses the long-term statistics of Home Assistant. This needs the **Recorder**, which is on by default.

### Watered and no data

- **Watered:** if soil moisture rises by at least 5 percentage points above the highest value of the last 24 hours and stays there for at least two hours, the plant counts as watered. The card therefore shows it after one to two hours, accurate to about one hour. Small amounts that the sensor hardly notices are missing.
- **No data since …:** if no sensor of a plant has reported anything for 24 hours, the card shows the time of the last value. Usually the battery is empty or the sensor is out of range.
- **Date and time:** the card goes by your Home Assistant profile: language, date format, time format and time zone. For notifications you set the date format in the automation, see [Notifications](#notifications).

### Forecast for the next watering

With **Show forecast for the next watering**, the card estimates when soil moisture reaches the warning limit of the plant. It is based on how fast the soil dries: the median of earlier dry spells of the last 60 days and, a few days after watering, half of it the current one.

The further away, the less accurate the estimate. That is why the card only names single days for the near future. Calculated with readings of 20 sensors from 6 to 18 months:

| Display | How often it was right |
| --- | --- |
| Water around today, around tomorrow, in about 2 or 3 days | off by 2 days at most in about 80 % of cases |
| Water in about 4 to 7 days | in a little more than half of the cases, otherwise mostly later |
| Water in more than a week | in about 85 % of cases |

- **Water now** is shown when moisture is already below the limit. If warnings are shown as text, "too dry" says so instead.
- **There is no forecast** for new plants without a history (for about a week), without a limit, without data and if the soil is not drying noticeably.
- If the forecast is always too early or too late, the warning limit of the species does not fit the plant. **Own limits** are made for that. Heating, summer or repotting change the drying as well, the forecast adapts to it gradually.

<!-- ha-marketplace:exclude-start -->
## Installation

### With the Marketplace

There are two steps: the first button downloads the files, the second one sets up the integration.

**Step 1: Download.** Open the repository in the Marketplace and download it, then restart Home Assistant. The Marketplace needs a connected GitHub account for repositories that are not in its catalog.

[![Step 1: Open this repository in the Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Kallimeister&repository=plant-manager&category=integration)

**Step 2: Set up, only after the restart.** Add the integration, then reload your browser once, so the card is available.

[![Step 2: Add the Plant Manager integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=plant_manager)

If the first button does not work: **Settings → Marketplace → Add from link**, enter `https://github.com/Kallimeister/plant-manager` and choose the type **Integration**.

### After an update

Restart Home Assistant. Pages and apps that were open at that time continue with the old version of the card. They therefore show a note with **Reload** at the bottom.

### Test beta versions

New versions are first published as a beta, for example `2.1.0b1`. They are only offered if you switch them on: open the repository in the Marketplace and choose **Include pre-releases** in the menu with the three dots. Betas then arrive like normal updates. With **Exclude pre-releases** in the same menu you only get stable versions again, starting with the next one. Create a backup before you install a beta.

### Manually

1. Download `plant_manager.zip` from the [latest release](https://github.com/Kallimeister/plant-manager/releases/latest) and unpack it to `/config/custom_components/plant_manager/`.
2. Restart Home Assistant.
3. Add **Plant Manager** under **Settings → Devices & services → Add integration**.

The integration needs Home Assistant 2026.12 or later. It was tested with 2026.12.4.
<!-- ha-marketplace:exclude-end -->

## Set up plants

### Plant data during setup

As long as there is no hub and no species, the setup asks for plant data first:

- **Import plant database:** choose the CSV file, see [step by step](#import-a-plant-database).
- **Connect Open Plantbook:** enter client ID and client secret, see [Choose the species](#2-choose-the-species).
- **Continue without plant data:** this works as well, the plants then have no limits for now.

![Setup: selection of the plant data](docs/images/setup-en.png)

After that you name the first hub and add plants. If you submit without a file or an account, you get back to the selection. Both are also available later in the [gear icon of a hub](#settings-of-the-integration). If you cancel after the import, the species are kept and the question is skipped next time.

### Hubs

A hub is a group of plants inside the integration, for example a room. You name the first one during setup. With several hubs you sort your plants, for example by room. A single hub is enough as well, because cards and notifications can also go by the area in Home Assistant.

- **Create:** with **Add hub** under **Settings → Devices & services → Plant Manager**, or while adding a plant with **Create a new hub**. Each name can be used once.
- **Rename or delete:** in the three-dot menu of the hub. Deleting it also removes all its plants.
- **Move a plant:** see [Edit, move and delete a plant](#5-edit-move-and-delete-a-plant).

- **Assign room and labels to all plants:** in the gear icon of the hub. The chosen **Room** replaces the current one of every plant in the hub, if empty it stays unchanged. **Labels** are added, existing ones are kept.

The hub is not the area in Home Assistant: putting a plant into the hub "Kitchen" does not change its area. You choose the room in the plant dialog or for the whole hub at once.

Every hub has a sensor **Need water**, for example `sensor.living_room_needs_water`. It counts the plants with moisture below the limit. Its attributes list their names: `plants` (all that need water), `critical` (the critical ones of them), `other_problems` (plants with another reading outside its limits) and `no_data` (plants without data). You can use them for your own cards and automations.

### 1. Add a plant

Open **Settings → Devices & services → Plant Manager**. There are two ways:

- **Accept a suggestion:** sensor devices that measure moisture and conductivity and do not belong to a plant yet are listed under **Discovered**. **Add** turns one into a plant. The area of the sensor and the hub with the same name are preselected. If there is no hub yet, **Create a new hub …** is preselected and the next step asks for its name. After the first hub is created, the suggestions appear one after another within a few seconds. If you do not want that, hide the suggestion for good with **Ignore** under **Devices & services**.
- **Add plant:** pick a sensor device to get suggestions for name, room and sensors, or leave it empty and enter everything manually.

![Overview with one suggestion and four plants](docs/images/plants-en.png)

Every plant has these fields:

| Field | Meaning |
| --- | --- |
| **Hub** | Hub of the plant. **Create a new hub** then asks for the **Name of the hub**. |
| **Sensor device** | only when adding by hand: fills in name, room and sensors |
| **Name** | name of the device and its entities. Name only the plant, for example "Pothos left", because the room has its own field. Home Assistant [combines area and name itself](https://www.home-assistant.io/docs/configuration/customizing-devices/). The entity IDs are created once from this name, for example `sensor.pothos_left_moisture`, and stay the same when you rename the plant. |
| **Species (Latin name)** | optional, sets the limits, see [Choose the species](#2-choose-the-species) |
| **Picture** or **Existing picture** | optional, see [Upload a picture](#3-upload-a-picture-optional) |
| **Room** | area in Home Assistant the plant device is assigned to. The one of the sensor is suggested, otherwise the area all plants of the hub have in common. |
| **Labels** | labels for the plant device. The ones all plants of the hub have are suggested. |
| **Location** | optional, exact spot in the room, for example "Shelf left". The card shows it to the right of the name. |
| **Soil moisture sensor**, **Conductivity sensor**, **Temperature sensor**, **Light sensor**, **Battery sensor** | the entities with the readings. All are optional, number helpers work as well. |
| **Own limits** | can be opened, limits for this plant only, see [Own limits](#own-limits-for-a-plant) |

Room and labels are only set when you save the dialog. If you change them on the device later, that stays, and the dialog shows the current state the next time you open it.

If a source is renamed in Home Assistant, the plant follows automatically.

Each plant then is a device with five sensors: moisture, conductivity, temperature, light and battery. Home Assistant keeps their history and long-term statistics. You can use the attributes `species`, `species_origin` (`own` or `imported`), `own_limits` (whether this plant has its own limits), `location_note`, `image_path`, `limits`, `chevron_level` and `source_entity` in automations. There are also:

| Attribute | Sensor | Meaning |
| --- | --- | --- |
| `last_watered` | moisture | when the plant was last watered, see [Watered and no data](#watered-and-no-data) |
| `water_in_days` | moisture | days until the warning limit, see [Forecast for the next watering](#forecast-for-the-next-watering). Empty without a forecast. |
| `no_data_since` | all | only present if the plant no longer gets data: time of the last value |
| `light_sum` | light | amount of light per day in mmol/m², average of the last days |
| `light_days` | light | number of days in the average |
| `light_base` | light | subtracted base value in lx |
| `light_peak` | light | brightest hour of the last 24 hours in lx |
| `level_since` | light | since when the rating applies |
| `rated_value`, `rated_unit` | light | the value the arrow belongs to, and its unit |

### 2. Choose the species

Species are listed by their Latin name. Type to filter the list.

![Search in the species list](docs/images/search-en.png)

The list is empty at the beginning. This is how to get species:

- **Open Plantbook:** register for free at [open.plantbook.io](https://open.plantbook.io), then enter client ID and client secret in Plant Manager with the gear icon of a hub under **Settings**. In the plant dialog, type the Latin name or a part of it, choose **Add custom item** and then pick one of the matches. The values become the critical limits and the warning starts earlier, with the same [default margins as for the database import](#import-a-plant-database). The limits are saved in your own species file together with their source and can be changed there.
- **Import a database:** about 5,500 species at once, see [Import a plant database](#import-a-plant-database).
- **Add your own:** with the gear icon of a hub under **Add or change a species**.

You can leave the field empty and choose the species later. The plant then shows its readings, but has no limits and does not warn. Plants with a species that is no longer known, for example after removing the database, are listed under **Settings → Repairs**.

#### Own limits for a plant

If a plant has a special spot or tolerates more than its species, open **Own limits** in the plant dialog. The limits of the species are shown above the fields. Every field you fill in replaces one of them, empty fields keep the value of the species. If the other limit of the same side no longer fits, it moves along: if your warning is below the critical limit of the species, for example, both apply from your value on. Own limits also work without any species.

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

Edit your dashboard, select **Add card** and look for **Plant Manager Card**. Under **Plants on the card** you have three options:

- **All plants of a hub:** the card shows everything in this **hub**. New, renamed, moved and deleted plants change along automatically. New cards start this way. Without an order of your own the plants are sorted by name, new ones appear at the end.
- **All plants of a room:** the same for a **room**, which is an area in Home Assistant, across all hubs. The area of the plant device counts. A different area of a single entity does not matter. Only the location of the plant is shown next to the name, because the room is the same for all of them.
- **Select one by one:** you choose plants and order yourself, also from different hubs. After you pick a device, the card fills in sensors, name and location.

Switching between them does not discard the plants you selected one by one.

For a hub or room, the list of plants is shown below. Everything in it only applies to this card:

- The arrows arrange the plants: **Move up**, **Move down**, and with a double arrow **Move to top** and **Move to bottom**.
- The eye switches between **Hide plant** and **Show plant**.
- Enter a different name in the text field: **Name for this card only**. If empty, the name of the plant applies. The device is not renamed.

The icons explain themselves when you point at them with the mouse.

![Card editor](docs/images/editor-en.png)

On a new card all switches are on, only **Customize colors** is off. Existing cards keep their look after an update. In YAML, without an entry `show_title`, `show_header`, `show_images`, `show_location` and `show_arrows` are on, the other switches are off.

| Setting | YAML | Meaning |
| --- | --- | --- |
| **Card title** | `title` | heading of the card |
| **Show title** | `show_title` | heading on or off |
| **Show header** | `show_header` | row with the names of the readings |
| **Show images** | `show_images` | picture to the left of the values |
| **Hide plants with no known entities** | `hide_empty` | hides plants selected one by one that have no sensors |
| **Show location** | `show_location` | location to the right of the name |
| **Show species** | `show_species` | Latin name below the plant name |
| **Show forecast for the next watering** | `show_forecast` | line "Water in about 2 days" below the values, see [Forecast for the next watering](#forecast-for-the-next-watering) |
| **Show when it was last watered** | `show_watered` | line "Watered 3 days ago" below the values, see [Watered and no data](#watered-and-no-data) |
| **Show arrows** | `show_arrows` | arrows below the readings, see [What the arrows mean](#what-the-arrows-mean) |
| **Show warnings as text** | `show_reasons` | the same in words below the plant, see [Urgency](#urgency) |
| **Sort by urgency** | `sort_urgent` | the most urgent ones first, see [Urgency](#urgency) |
| **Values in the card** | `hide_values` | one switch each for moisture, temperature, light, conductivity and battery. In YAML you list the hidden ones: `moisture`, `temp`, `light`, `conduct`, `battery`. Hidden values do not count for the urgency. They are still measured and reported. |
| **Show light as** | `light_as` | right below the switch for light: **Amount of light per day (mmol/m²)** (`amount`, default) or **Current brightness (lx)** (`lux`), for all plants on the card. The rating stays the same, see [Light](#light). Sensors that do not belong to the Plant Manager keep their own value. |
| **Plants on the card**, **Hub** | `hub` | ID of the hub, easiest to choose in the editor |
| **Plants on the card**, **Room** | `area` | ID of the area. Without `hub` and `area` the list `plants` applies. |
| in the list of the hub or room | `order`, `hidden`, `names` | device IDs of the plants in the order you chose, those of the hidden ones, and an own name per device ID. They stay valid when you rename a plant. |
| **Customize colors** | `icon_colors` | one color per icon: `moisture`, `temp`, `light`, `conduct`, `battery`. When you switch it on, colors are suggested and you can change each one. Switched off, the standard color of your theme applies. |

#### Urgency

Arrows, warnings as text and sorting can be switched on and off independently of each other.

With **Show warnings as text**, every plant that needs attention says what is wrong, for example "Critical: too dry, too dark" in red and "Warning: too little fertilizer" in orange. If the card is sorted, you also see why a plant is at the top.

**Sort by urgency** uses this order:

1. plants with critical values
2. plants without data
3. plants with warnings
4. all others

Within a level the most important value decides: moisture, then temperature, conductivity, light and battery. So a critically dry plant is always above one that only lacks light. Further values only count if the most important one is the same. If everything is equal, the order of the card applies. Hidden values do not count and are not named.

For plants selected one by one, **Add plant** adds another one. Each plant has:

- **Device:** the plant from the integration. It fills in the other fields.
- **Moisture entity**, **Temperature entity**, **Light entity**, **Conductivity entity**, **Battery entity:** override single sensors. This way the card can also show sensors that do not belong to Plant Manager.
- **Name** and **Location:** own text for this card only.
- **Own picture:** only applies as long as none is uploaded for the plant. If empty, the picture of the plant is used.
- The arrows arrange the list as described above, **Remove** takes out a plant. **Show details** and **Hide details** open and close one plant, **Expand all** and **Collapse all** the whole list.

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

All plants of a room, urgent ones first and without light and battery:

```yaml
type: custom:pm-plant-card
title: Kitchen
area: kitchen
show_watered: true
sort_urgent: true
hide_values:
  - light
  - battery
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
  moisture: "#4a5cff"
  temp: "#fb0000"
  light: "#e3bd37"
  conduct: "#10b618"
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

## Settings of the integration

The gear icon of a hub opens this menu:

- **Assign room and labels to all plants:** see [Hubs](#hubs). This is the only item that applies to this hub only.
- **Settings**
  - **File of custom species:** location of the [species profiles](#species-profiles).
  - **Picture folder:** folder for **Existing picture**.
  - **Open Plantbook: client ID** and **Open Plantbook: client secret:** your access for the [species search](#2-choose-the-species). It is checked when you save.
- **Add or change a species:** enter limits per reading, each with too low, critically low, too high and critically high. For light, the lower limits apply to the [amount per day](#light) in mmol/m², the upper ones to the brightness in lx. Empty fields are not checked.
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
      "light_sum": { "low2": 300, "low1": 400 },
      "light": { "high1": 10000, "high2": 12000 }
    }
  }
}
```

`light_sum` is the [amount of light per day](#light) in mmol/m², `light` the brightness in lx. Without `light_sum` it is converted from `low1` and `low2` or `min` of `light`.

Profiles with only `min` and `max` also work: up to 20 % outside counts as low or high, more as critical. For the battery there is one warning value for all plants, `battery_warn`, 10 % if not set. Your own file wins over imported species with the same name. To use only the imported ones, enter another file that does not exist yet, for example `/config/plant_manager/my_species.json`, under **File of custom species**. The old file stays where it is.

Your own file is `/config/plant_manager/custom_profiles.json`, the path can be changed in the settings. [`examples/custom_profiles.json`](examples/custom_profiles.json) shows the format. A faulty profile is skipped and reported under **Settings → Repairs**, all others keep working. If the whole file is not readable, only the imported species are available until it is corrected.

## Import a plant database

[MiFloraDB](https://github.com/khronimo/MiFloraDB) has limits for about 5,500 species. The data is **not part of this repository**, you download it yourself:

1. Open the file [`PlantDB_5335_U0.csv`](https://github.com/khronimo/MiFloraDB/blob/HEAD/PlantDB_5335_U0.csv) on GitHub and save it to your device with the **Download raw file** icon at the top right. Do not open and save it with Excel, this can change the values.
2. Choose **Import plant database** during setup, or later under **Settings → Devices & services → Plant Manager** with the gear icon of a hub. Then select the file.
3. Start with **Submit**. You then see how many species were imported and which rows were skipped.
4. When you add or edit a plant, search for the species, for example `Monstera`.

The species are then listed by their Latin names. The values of the database are used as **critical** limits. The warning starts earlier by a margin:

| Value | Margin | Example: database | Warning |
| --- | --- | --- | --- |
| Moisture | 5 percentage points | 20 to 60 % | below 25 %, above 55 % |
| Temperature | 2 °C | 10 to 32 °C | below 12 °C, above 30 °C |
| Conductivity | 150 µS/cm | 300 to 2000 µS/cm | below 450, above 1850 µS/cm |
| Light, too dark | 20 % of the limit | at least 3000 mmol/m² per day | below 3600 mmol/m² |
| Light, too bright | 20 % of the limit | at most 20000 lx | above 16000 lx |

**Margin for moisture**, **Margin for conductivity**, **Margin for temperature** and **Margin for light** can be set during the import. To change them later, open the same dialog and leave the field **CSV file** empty. If the range of a species is too narrow, they are reduced. Faulty rows are skipped and listed after the import. Your own species always take precedence and are never changed. The import can be removed in the same menu.

If you imported the database with 2.0.0b4 or earlier, the amounts of light are missing. **Settings → Repairs** then shows a note: import the same file again, plants and settings are kept.

> [!WARNING]
> MiFloraDB names GPL-3.0 as its license, but describes the data as copied from the Xiaomi app. Whether it may be passed on freely is therefore unclear. Use it for yourself only.

## Notifications

The blueprint reports plants with values outside their limits. New plants are included automatically.

**It is already there:** at startup the integration puts it in place in the system language of Home Assistant, as "Plant notifications (Plant Manager)". Choose it in the list of blueprints to create an automation from it.

[![Open the blueprints](https://my.home-assistant.io/badges/blueprints.svg)](https://my.home-assistant.io/redirect/blueprints/)

- When the integration is updated, the blueprint is updated with it after the restart. Your automations and their settings are kept and use the new version.
- **If you changed it yourself, your version stays as it is.** The current one is then added as `plant_manager/plant_notifications.yaml`. If you want to change something, it is best to do that in a copy with its own name.
- If you imported it by hand before, that file is updated in its place and language. There is no second copy.
- If you delete it, it comes back at the next start.
- The language of the system counts, not the one of your user. If you want another one, import it by hand: [Dutch](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FKallimeister%2Fplant-manager%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant_manager%2Fplant_notifications_nl.yaml), [English](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FKallimeister%2Fplant-manager%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant_manager%2Fplant_notifications_en.yaml), [French](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FKallimeister%2Fplant-manager%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant_manager%2Fplant_notifications_fr.yaml), [German](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FKallimeister%2Fplant-manager%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant_manager%2Fplant_notifications_de.yaml), [Italian](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FKallimeister%2Fplant-manager%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant_manager%2Fplant_notifications_it.yaml), [Polish](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FKallimeister%2Fplant-manager%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant_manager%2Fplant_notifications_pl.yaml), [Portuguese (Brazil)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FKallimeister%2Fplant-manager%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant_manager%2Fplant_notifications_pt-BR.yaml), [Spanish](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FKallimeister%2Fplant-manager%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant_manager%2Fplant_notifications_es.yaml).

**Simplest case:** add one recipient with a name and your phone. It gets a message with all affected plants every day at 7 pm.

| Setting | Meaning |
| --- | --- |
| **Recipients** | as many as you like, with the fields of the next table |
| **Time**, **Weekdays** | when the daily check runs |
| **Warn about** | reading and direction, each can be chosen: moisture, conductivity, temperature and light either too low or too high, the battery only too low. The default is moisture and conductivity too low. |
| **Report critical values only** | leaves out values in the warning range |
| **Show value and limit** | for critical values, for all reports or never, for example "Monstera: 12 < 15 %" |
| **Report missing values** | lists plants without a value, for example because of an empty battery. If no sensor of the plant has reported anything for 24 hours, it is listed with the date of the last value. The daily check does this once per outage (default), every day or never. Checks by hand always list these plants, unless “Never” is chosen. |
| **Send a message if everything is fine** | only for checks by hand, always or never |
| **Separate messages** | otherwise everything comes in one message |
| **Separated by** | one message per area or per hub |
| **Maximum number of lines** | the number of lines your phone shows, 10 by default, see [Long messages](#long-messages). With 0 messages are never shortened. |
| **Title**, **Date format** | `{area}` stands for the area or hub, `{date}` for the date |
| **Instead of the area or hub in a combined message**, **Plants without an area** | labels if there is no area |
| **Number instead of names** | text if there is no room for the names. `{count}` stands for the number. |
| **Critically low**, **Low**, **Critically high**, **High**, **No value**, **Everything is fine** | texts of the message |

| Field per recipient | Meaning |
| --- | --- |
| **Name** | any name |
| **Devices (notify entities)** | for example a phone with the Companion app |
| **Or an action** | for example `notify.family`. The action has to exist, otherwise the run stops there. |
| **Only plants of this hub**, **Another hub**, **One more hub** | up to three hubs |
| **Only plants in these areas** | based on the area of the plant device. If hubs are chosen as well, every plant in one of them counts. Without hub and area a recipient gets all plants. |
| **Still report all plants every day** | the selection then only applies to checks by hand with **My plants** |
| **Person** | only needed for [checks by hand](#check-by-hand-with-buttons-on-the-dashboard): it tells who gets the message when you press a button |

**Light** is only reported by the daily check if its rating has changed since the last one, because it often stays the same for weeks. Checks by hand always include it.

#### Long messages

Phones do not show long notifications completely. Android limits the height of an expanded notification, so how much text fits depends on the device and the font size. On a Pixel 8 Pro it is 10 lines, which is the default. That is why the blueprint shortens messages itself, each kind of warning on its own and only as far as needed:

1. with names and readings: "Critically low: Ivy: 4 < 15 %, Monstera: 12 < 15 %"
2. only with names: "Critically low: Ivy, Monstera"
3. only with the number: "Critically low: 9 plants"

The room goes to the names first and then to the readings, each in this order: critical values, warnings, plants without a value, light last. Within these, moisture comes first. No kind of warning is left out completely. If there are more of them than lines allowed, the message gets longer.

The calculation assumes just under 40 characters per line. If something is still cut off, for example because of a large font, enter a smaller **Maximum number of lines**. If your device shows more, enter a larger one.

### Check by hand with buttons on the dashboard

The action **Check plants** (`plant_manager.check_plants`) sends you a message right away. Only the person who presses the button gets it. In the field **Plants** you choose:

- **All plants:** all plants of all hubs.
- **My plants:** only those of your hubs and areas, as set for you as a recipient.

![Two buttons: Check all plants and My plants](docs/images/buttons-en.png)

**Before you start:** the automation from the blueprint needs a recipient for you with your **Person** set. This person has to be linked to your user under **Settings → People**.

**Both buttons to copy:**

1. Open your dashboard, click the pencil at the top right and then **Add card**.
2. In the tab **By card**, choose **Manual** at the very bottom, replace the content with this example and save.

```yaml
type: horizontal-stack
cards:
  - type: button
    name: Check all plants
    icon: mdi:flower
    icon_height: 32px
    tap_action:
      action: perform-action
      perform_action: plant_manager.check_plants
      data:
        plants: all
  - type: button
    name: My plants
    icon: mdi:flower-outline
    icon_height: 32px
    tap_action:
      action: perform-action
      perform_action: plant_manager.check_plants
      data:
        plants: mine
```

**Or put them together one by one:**

1. **Add card** and choose the **Button** card in the tab **By card**. Leave the entity empty.
2. Enter **Name** and **Icon**, for example `mdi:flower`.
3. Under **Interactions → Tap behavior**, choose **Perform action**, then the action **Plant Manager: Check plants** and all or my plants in **Plants**.

Any other card that can perform an action when tapped works the same way.

**Nothing arrives?** If the automation is missing or switched off, a message at the bottom of the screen says so. If you see neither this nor a notification, the person is probably missing for the recipient, or **Send a message if everything is fine** is set to "Never".

<details>
<summary>In scripts and automations</summary>

The action needs a user who starts it. In automations, fire the event `plant_manager_check` instead. Without further details, the message then goes to all recipients like in the daily check:

```yaml
actions:
  - event: plant_manager_check
```

Scripts that fire the event with `scope: mine` or `scope: all` keep working and do the same as the action:

```yaml
actions:
  - event: plant_manager_check
    event_data:
      scope: mine
```
</details>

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

All languages were created with AI and not checked by native speakers. New languages and corrections come in through GitHub:

- **Without knowing Git:** [open an issue with the template](https://github.com/Kallimeister/plant-manager/issues/new?template=translation.yml) and paste the texts there.
- **As a pull request:** as described here.

1. Copy the block `en` in [`languages.json`](languages.json), name it after the language code (for example `sv`) and translate the texts. Missing texts appear in English. The names of the limits are kept once in the block `limits`. With `also` the texts apply to further codes, for example `pt` for `pt-BR`.
2. Run `npm install` and `npm run build`. This writes the card and the files Home Assistant expects under `translations/`, and the blueprint of the language.
3. Open a pull request against the branch `beta`.

## Development

| Path | Content |
| --- | --- |
| `custom_components/plant_manager/` | integration, including the built card in `www/` and the built blueprints in `blueprints/` |
| `src/` | source of the card |
| `src/blueprint.yaml` | template of the blueprints |
| `languages.json` | all texts of the integration, the card, the editor and the blueprint |
| `blueprints/`, `examples/` | the same blueprints for importing by hand and an example of species profiles |

`npm run build` creates the generated files, `npm run check` verifies version, changelog, generated files and instructions. `sh scripts/test.sh` tests dialogs, rating and blueprint. It needs Python 3.14 and installs a test version of Home Assistant, best used in a virtual environment. Every blueprint contains a checksum of its content, which the integration uses to recognize versions changed by hand. Every change of a feature includes both READMEs and the changelog. The check fails if a setting of the user interface is missing in a README, and GitHub points out code changes without a change of README and changelog. The version number is only kept in `manifest.json` and follows [Semantic Versioning](https://semver.org/).

### Releases

Version numbers have three parts, for example `2.1.3`: the first goes up with a complete overhaul, the second with new features, the third with bug fixes only. Betas add `b1`, `b2` and so on.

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

**Species** are not included. The values in the examples are estimates made with AI, not measurements.

**Light:** the factor between lux and photons comes from the documentation of [Olen/homeassistant-plant](https://github.com/Olen/homeassistant-plant/blob/main/DLI.md). The amounts of light in MiFloraDB and Open Plantbook only carry the unit mmol. That they apply per square meter and day is not officially documented, but fits the magnitudes ([discussion](https://github.com/Olen/homeassistant-plant/issues/52)).

**Open Plantbook:** values from [Open Plantbook](https://open.plantbook.io) are not part of this repository. They are only requested with your own access and saved in your own file, together with their source. We did not find a license for the data on the site, so check the terms before you pass on values taken from there.

**Left out on purpose:** values from the database of the Xiaomi app Flower Care and copies of it such as [MiFloraDB](https://github.com/khronimo/MiFloraDB), because the rights to them are not clear. You can [import](#import-a-plant-database) a file you downloaded yourself, it stays in your Home Assistant.

## Support and license

Please report problems as an [issue](https://github.com/Kallimeister/plant-manager/issues). License: [MIT](LICENSE).
