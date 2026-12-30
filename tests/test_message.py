"""The blueprint shortens messages to the number of lines a phone shows. Plants are invented."""
import pytest
from homeassistant.helpers.template import Template
from homeassistant.util.yaml import load_yaml_dict

from custom_components.plant_manager.blueprint import shipped_file


@pytest.fixture
def render(hass):
    variables = load_yaml_dict(shipped_file("en"))["actions"][0]["variables"]

    def _render(values, max_lines):
        result = Template(variables["messages"], hass).async_render({
            "recipients": [{"name": "A", "action": "notify.a"}], "scope": "", "user_id": "", "manual": False,
            "metrics": ["moisture", "conductivity", "illuminance"], "split_by": "area", "per_area": False,
            "all_ok": "never", "title": "", "date_format": "%d", "text_all_areas": "", "text_no_area": "",
            "text_ok": "", "text_missing": "No value", "text_count": "{count} plants",
            "text_levels": {"-2": "Critically low", "-1": "Low"}, "values": values, "max_lines": max_lines,
        })
        return result[0]["message"].split("\n")

    return _render


def values(metric, level, *plants, reading=": 25 < 1600 mmol/m²"):
    return [
        {"area": "", "area_name": "", "hub": "", "hub_name": "", "plant": plant, "metric": metric,
         "level": level, "text": plant + reading}
        for plant in plants
    ]


MANY = (
    values("illuminance", -2, *(f"Invented plant {i}" for i in range(20)))
    + values("conductivity", -2, *(f"Fern {c}" for c in "ABCDEFGHIJKL"))
    + values("moisture", -2, "Ivy", "Aloe", reading=": 4 < 15 %")
    + values("moisture", -1, "Cactus", reading="")
)


def test_shortened_by_importance(render):
    assert render(MANY, 10) == [
        "🚨💧 Critically low: Aloe: 4 < 15 %, Ivy: 4 < 15 %",
        "🚨⚡ Critically low: " + ", ".join(f"Fern {c}" for c in "ABCDEFGHIJKL"),
        "🚨☀️ Critically low: 20 plants",
        "",
        "⚠️💧 Low: Cactus",
    ]


def test_never_shortened(render):
    lines = render(MANY, 0)
    assert "Invented plant 19: 25 < 1600 mmol/m²" in lines[2]


def test_every_kind_of_warning_stays(render):
    lines = render(MANY, 1)
    assert lines == [
        "🚨💧 Critically low: 2 plants", "🚨⚡ Critically low: 12 plants", "🚨☀️ Critically low: 20 plants",
        "⚠️💧 Low: Cactus",
    ]
