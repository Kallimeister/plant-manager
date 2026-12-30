# Rules for changes in this repository

- Every change of a feature, setting or text also updates **README.md, README.de.md and CHANGELOG.md** in the same commit. Both READMEs explain every feature and every setting, with the same content in English and German. Update the example pictures in `docs/images/` if the user interface looks different afterwards.
- `npm run check` has to pass. It fails if a setting from `languages.json`, the blueprint or the card is missing in a README.
- **CHANGELOG.md only lists what is new, one section per version.** A beta section holds the changes since the version before it (beta or stable), a stable section all changes since the last stable release, combined from its betas. Never repeat entries of an older version in a beta section. If the version in `manifest.json` is already released, raise the beta number and start a new section with the first change. The section becomes the release text.
- All texts live in `languages.json`. Run `npm run build` after changing it, `src/` or `src/blueprint.yaml`, and never edit generated files.
- The version number is only in `custom_components/plant_manager/manifest.json`. First number: complete overhaul, second: new feature, third: bug fixes.
- **Changes go to the branch `dev`, never directly to `beta` or `main`.** `beta` only changes when a beta is released. Follow the steps under "Releases" in the README: collect, preview with all changes and new defaults, beta, stable after at least two days without errors. Every release needs the approval of the owner.
- This repository is public: no personal data, credentials or real names of rooms and people, and no data from plant databases without a clear license. Name sources and licenses of anything taken from elsewhere.
