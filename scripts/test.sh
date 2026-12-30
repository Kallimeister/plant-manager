#!/bin/sh
# Installs Home Assistant for tests into the current Python environment (3.14) and runs the tests
set -e
cd "$(dirname "$0")/.."
python -m pip install -q pytest-homeassistant-custom-component==0.13.375
constraints=$(python -c "import homeassistant, pathlib; print(pathlib.Path(homeassistant.__file__).parent / 'package_constraints.txt')")
python -m pip install -q -c "$constraints" home-assistant-frontend habluetooth pillow
python -m pytest "$@"
