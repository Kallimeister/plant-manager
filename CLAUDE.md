# Rules for changes in this repository

- Every change of a feature, setting or text also updates **README.md, README.de.md and CHANGELOG.md** in the same commit. Both READMEs explain every feature and every setting, with the same content in English and German. Update the example pictures in `docs/images/` if the user interface looks different afterwards.
- `npm run check` has to pass. It fails if a setting from `languages.json`, the blueprint or the card is missing in a README.
- All texts live in `languages.json`. Run `npm run build` after changing it, `src/` or `src/blueprint.yaml`, and never edit generated files.
- The version number is only in `custom_components/plant_manager/manifest.json`. Changes go to the branch `beta` first, see "Releases" in the README.
- This repository is public: no personal data, credentials or real names of rooms and people, and no data from plant databases without a clear license. Name sources and licenses of anything taken from elsewhere.
