# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), version numbers mean: complete overhaul, new feature, bug fix.

Every section only lists what is new: a beta compared to the version before it, a stable release compared to the last stable release.

## [2.1.0b2] - 2026-12-30

### Changed

- Notifications: the default of **Report missing values** is now "every day", together with the other warnings, as in 2.0.0. This also applies to automations with the former switch on or untouched. "Once per outage" remains available.

## [2.1.0b1] - 2026-12-30

### Added

- Settings: **Language of the notifications**. The blueprint and the texts of its messages can have another language than Home Assistant. Automations and their settings are kept.

### Changed

- Notifications: **Report missing values** is now a choice instead of a switch: once per outage (default), every day or never. Until now the daily check repeated these plants every day. Existing automations: the switch on or untouched becomes "once per outage", off becomes "never". The form shows no choice there until you pick one. Checks by hand still list these plants every time, unless "never" is chosen.

### Removed

- The blueprint can no longer be imported from GitHub, the integration puts it in place itself. An imported one is still updated at its place and in its language, automations keep working. It only loses its GitHub address, so tools such as Spook no longer report updates that are not released yet.

## [2.0.0] - 2026-12-30

First stable release of Plant Manager, the successor of [Plant Card](https://github.com/Kallimeister/plant-card) 1.0.0. Everything in it was generated with AI. This section combines all changes of the betas.

### Before you install

- Home Assistant 2026.12 or later is required.
- Plant Card 1.0.0 was only a dashboard card. The old card is not included, both can be installed side by side.
- If you used the earlier, unpublished integration 0.2.3: create a backup first and remove the dashboard resource of the card in `/config/www/`. Each plant is moved to its own entry on the first start. Entity IDs, history, areas, labels and own names are kept.
- If you tested a beta: plants, settings and cards are kept.

### Added

**Plants**

- Integration `plant_manager`: one device per plant with moisture, temperature, light, conductivity and battery, rated by limits per species. Single plants can have their own limits.
- Hubs group plants, for example by room. Plants can be moved to another hub, entity IDs, history, area, labels and picture are kept. Room and labels can be set per plant or for a whole hub.
- Suggestions for plant sensors that are already in Home Assistant and do not belong to a plant yet.
- Pictures are uploaded and cropped in the plant dialog and kept in the image storage of Home Assistant. You can choose a different part later.
- Long-term statistics for all readings. Plants follow when a source sensor is renamed.

**Species**

- Search at [Open Plantbook](https://open.plantbook.io) with your own free access, import of a plant database you download yourself ([MiFloraDB](https://github.com/khronimo/MiFloraDB), about 5,500 species), or your own file. The setup asks for it before the first hub. No plant data is part of this repository.
- The values of a database become the critical limits, the warning starts earlier by adjustable margins.

**Ratings**

- Light is rated by the amount per day, averaged over the last 7 days. The light that a sensor reports in the dark is subtracted. "Too bright" goes by the brightest hour of the day.
- The integration detects when a plant was last watered and forecasts the next watering from earlier dry spells (`last_watered`, `water_in_days`).
- Every hub has a sensor that counts the plants that need water. Plants without data for 24 hours are pointed out.

**Card**

- Card `custom:pm-plant-card` with visual editor, loaded by the integration without a dashboard resource. It shows all plants of a hub or a room and updates on its own, or plants selected one by one.
- Arrows, warnings as text, sorting by urgency, forecast, last watering, species, location, pictures and every reading have their own switch. On a new card all of them are on.
- Light as amount per day in mmol/m² or as current brightness in lx, own colors, order, names and hidden plants per card.
- Dates and times follow the settings of your Home Assistant profile.
- After an update, open pages show a note with a button to reload them.

**Notifications**

- Blueprint for notifications, daily or by hand, for any number of recipients. It can be limited to and separated by areas or hubs, and you choose per reading whether too low or too high is reported. The integration installs and updates it, a version changed by hand is never overwritten.
- Messages are shortened to the number of lines that your phone shows (10 by default, adjustable). No kind of warning is left out.
- Action "Check plants" for buttons on the dashboard, for all plants or your own ones.

**Languages and instructions**

- German and English, plus Dutch, French, Italian, Polish, Portuguese (Brazil) and Spanish, all machine translated and in one file, `languages.json`.
- Instructions in English and German that explain every setting, with sources, licenses and an AI notice.

### Changed compared to 0.2.3

- One version number for the integration and the card. Before, the integration was at 0.2.3 and the card at 0.2.10.
- The display names of the sensors follow the language of Home Assistant, for example "Monstera Feuchtigkeit" instead of "Monstera Moisture".
- Conductivity has the matching device class and unit of Home Assistant.
- The card shows the picture of the plant. A picture uploaded in the integration takes precedence over one set in the card.

### Removed compared to 0.2.3

- The built-in species. Plants whose species is no longer known are listed under Repairs.

### Fixed compared to 0.2.3

- Card editor in current Home Assistant versions: the title field was missing and the buttons had no style.
- Card editor: a change discarded settings of Home Assistant such as layout and visibility of the card.
- With several hubs, reloading one no longer removes the species for the others, and settings apply to all hubs.
- A faulty species is skipped and reported under Repairs. Before, the whole list was lost.
- Special characters in names, locations and picture paths no longer break the card.

## [2.0.0b7] - 2026-12-30

### Changed

- The card shows dates and times by all settings of your Home Assistant profile: language, date format, time format and time zone. Before, it only used the language.
- New cards start with all switches on, except "Customize colors". Existing cards keep their look.
- Card editor: "Show light as" is now right below the switch for light.

## [2.0.0b6] - 2026-12-30

### Added

- Card setting "Show light as": amount of light per day in mmol/m² or current brightness in lx, for the whole card.
- Warnings as text below each plant, for example "Critical: too dry, too dark", with their own switch. The arrows can be switched off as well. Both are independent of sorting by urgency.
- Forecast for the next watering in the card, with its own switch, and as the attribute `water_in_days` of the moisture sensor.
- Action "Check plants" for buttons on the dashboard, for all plants or your own ones, without a script. The instructions have an example to copy. Scripts that fire the event `plant_manager_check` keep working.
- Notifications are shortened to the number of lines that your phone shows (10 by default, adjustable). If there is not enough room, a warning only has the names or the number of plants instead of all readings, starting with light. No kind of warning is left out.

### Changed

- The card no longer mixes units for light. Plants without a rating show a dash instead of the current value in lx, with a hint when you point at it.
- Sorting by urgency goes by the most important value: moisture, then temperature, conductivity, light and battery. Before, only the number of problems counted.

### Fixed

- Card editor: the color fields were black when a card with own colors was opened.
- Long locations next to the name are also aligned to the right when they take several lines.

## [2.0.0b5] - 2026-12-30

### Added

- Light is rated by the amount per day, averaged over the last 7 days, instead of the value of the moment. The light that a sensor reports in the dark is subtracted. "Too bright" goes by the brightest hour of the day.
- Own limits for single plants, in the plant dialog.
- Room and labels can be set in the plant dialog, and for all plants of a hub at once in its menu.
- The card shows when a plant was last watered and lists the most urgent plants first, each with its own switch.
- The card can show all plants of a room, not only of a hub.
- Card editor: hide single values such as light, move plants to the top or bottom with one click, and give plants another name for this card only. Icons explain themselves when you point at them.
- Plants without data for 24 hours are shown with the time of the last value.
- Every hub has a sensor that counts the plants that need water.
- The integration puts the notification blueprint in place in the system language and updates it. A version changed by hand is never overwritten.
- Notifications can be limited to hubs and separated by hub, not only by area.
- The setup asks for plant data before the first hub: import the database, connect Open Plantbook or skip.
- Dutch, French, Italian, Polish, Portuguese (Brazil) and Spanish, machine translated.
- After an update, open pages show a note with a button to reload them.
- Hints about hubs and areas in the dialogs, and suggested colors when you switch on "Customize colors".

### Changed

- Notifications: too low or too high is now chosen per reading and replaces the settings "Values" and "Limits". Automations keep working with their previous selection.
- The database import now also reads the amount of light. If you imported it before, a repair note asks you to import the file once more.

### Removed

- The 22 built-in species. Species come from Open Plantbook, an imported database or your own file. Plants whose species is no longer known are listed under Repairs.

### Fixed

- The notification blueprint no longer causes the message of the integration Spook about the unknown area `*`.
- On narrow screens, the names of the values at the top of the card no longer overlap.

## [2.0.0b4] - 2026-12-30

### Added

- Card editor: with all plants of a hub, you can arrange them and hide single ones. This only applies to the card, new plants still appear on their own at the end.
- Card editor: colors of the icons, behind the switch "Customize colors". Before, they could only be set in YAML.
- The whole picture is kept. When you edit a plant, you can choose a different part of it. Pictures cropped with 2.0.0b3 only contain the part chosen back then.

### Changed

- Uploading and cropping now happen in one field of the plant dialog. The extra step and the small second preview are gone.
- If the app or the browser still shows an older version of the page, an extra step says so and offers the standard upload field. Before, the field for cropping was missing without a note.

### Fixed

- Card editor: a change discarded settings of Home Assistant such as layout and visibility of the card.
- The card and the picture field were missing on pages opened while there was no hub or while the only hub was reloading.

## [2.0.0b3] - 2026-12-30

### Added

- A new picture is shown before the plant is saved. You choose the part that the card shows, or upload another picture.

### Fixed

- Uploaded pictures of a cancelled dialog stayed in Home Assistant until the next restart. They are removed right away.

## [2.0.0b2] - 2026-12-30

### Added

- New attribute `species_origin` shows whether a species is your own, imported or built in. After an import you see how many of your own species take precedence.
- The plant dialog and the beginning of the instructions point to the import of a plant database, also when a species is not found.
- Added automatic tests of the dialogs, including the first start without a hub.

### Changed

- Clearer labels and explanations for all fields of the plant dialog and the settings. They recommend names without the room, as Home Assistant does.

### Fixed

- Accepting a suggested sensor failed with "500 Internal Server Error" when there was no hub. The dialog now preselects a new hub.
- When many sensors were suggested at once, an open integration page showed only some of them until it was reloaded.
- Settings such as the file of custom species applied only to one hub, although species are shared. A further hub could bring back the species of the default file. Settings now apply to all hubs, also to new ones.

## [2.0.0b1] - 2026-12-30

First release as a complete package. Everything in it was generated with AI.

### Before you install

- Home Assistant 2026.12 or later is required.
- This repository is the successor of [Plant Card](https://github.com/Kallimeister/plant-card) 1.0.0, a dashboard card. The old card is not included. Both can be installed side by side.
- If you used the earlier, unpublished integration 0.2.3: create a backup first and remove the dashboard resource of the card in `/config/www/`. Each plant is moved to its own entry on the first start. Entity IDs, history, areas, labels and own names are kept. The display names of the sensors follow the language of Home Assistant, for example "Monstera Feuchtigkeit" instead of "Monstera Moisture".

### Added

- Integration `plant_manager`: one device per plant, limits per species, attribute `chevron_level`.
- Each plant is its own entry that can be edited and deleted on its own.
- Hubs group plants, for example by room. The hub can always be chosen or created while adding a plant, and the one named like the area of the sensor is preselected.
- Plants can be moved to another hub. Entity IDs, history, area, labels and picture are kept.
- Suggestions for plant sensors that are already in Home Assistant and do not belong to a plant yet.
- Upload of pictures in the plant dialog. They are scaled down, saved without metadata in the image storage of Home Assistant and removed when they are no longer used.
- 22 built-in species with a searchable list of Latin names. Own species take precedence.
- Search for further species at [Open Plantbook](https://open.plantbook.io) with your own free access. The values become the critical limits, the warning starts earlier. The source is saved along with the values.
- Import of a plant database you download yourself ([MiFloraDB](https://github.com/khronimo/MiFloraDB), about 5,500 species). Its values become the critical limits, the warning starts earlier by adjustable margins. The data is not part of this repository.
- Long-term statistics for all readings.
- Plants follow when a source sensor is renamed.
- New card `custom:pm-plant-card` with visual editor: all plants of a hub that update on their own or plants selected one by one, fill in from a device, reorder, collapse and expand all. It is loaded by the integration, no dashboard resource needed.
- Blueprint for notifications, daily or by hand: any number of recipients, optional areas and people, selectable readings and limits, all texts adjustable, in German and English.
- German and English for the integration, the card, the editor and the blueprint, all in `languages.json`.
- Icon, changelog, automatic checks, buttons for installation, instructions in English and German that explain every setting, with an AI notice, sources and licenses.

### Changed compared to 0.2.3

- One version number for the integration and the card. Before, the integration was at 0.2.3 and the card at 0.2.10.
- A new hub asks for its name.
- The card uses the language of the Home Assistant profile.
- The card shows the picture of the plant. A picture uploaded in the integration takes precedence over one set in the card.
- New cards show the species. Existing cards look the same as before.
- Conductivity has the matching device class and unit of Home Assistant.

### Fixed compared to 0.2.3

- Card editor in current Home Assistant versions: the title field was missing and the buttons had no style.
- With several hubs, reloading one no longer removes the species profiles for the others.
- A faulty species profile is skipped and reported under Repairs. Before, the whole list was lost.
- Special characters in names, locations and picture paths no longer break the card.

[2.1.0b2]: https://github.com/Kallimeister/plant-manager/compare/2.1.0b1...2.1.0b2
[2.1.0b1]: https://github.com/Kallimeister/plant-manager/compare/2.0.0...2.1.0b1
[2.0.0]: https://github.com/Kallimeister/plant-manager/compare/2.0.0b6...2.0.0
[2.0.0b6]: https://github.com/Kallimeister/plant-manager/compare/2.0.0b5...2.0.0b6
[2.0.0b5]: https://github.com/Kallimeister/plant-manager/compare/2.0.0b4...2.0.0b5
[2.0.0b4]: https://github.com/Kallimeister/plant-manager/compare/2.0.0b3...2.0.0b4
[2.0.0b3]: https://github.com/Kallimeister/plant-manager/compare/2.0.0b2...2.0.0b3
[2.0.0b2]: https://github.com/Kallimeister/plant-manager/compare/2.0.0b1...2.0.0b2
[2.0.0b1]: https://github.com/Kallimeister/plant-manager/releases/tag/2.0.0b1
