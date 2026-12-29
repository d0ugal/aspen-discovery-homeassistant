"""Checks that names and icons are complete."""

from __future__ import annotations

import json
from pathlib import Path

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

INTEGRATION = Path(__file__).parent.parent / "custom_components/aspen_discovery"


def _load(name: str) -> dict:
    return json.loads((INTEGRATION / name).read_text())


def test_english_translation_matches_the_strings() -> None:
    # Home Assistant only reads translations/ for custom integrations.
    assert _load("translations/en.json") == _load("strings.json")


async def test_every_entity_has_a_name_and_an_icon(
    hass: HomeAssistant, setup, entry: MockConfigEntry, entity_registry: er.EntityRegistry
) -> None:
    await setup(entry)

    used: dict[str, set[str]] = {}
    for item in er.async_entries_for_config_entry(entity_registry, entry.entry_id):
        used.setdefault(item.domain, set()).add(item.translation_key)

    for file in ("strings.json", "icons.json"):
        assert {domain: set(keys) for domain, keys in _load(file)["entity"].items()} == used
