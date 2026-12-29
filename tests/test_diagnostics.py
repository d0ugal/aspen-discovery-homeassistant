"""Tests for diagnostics, which end up in public bug reports."""

from __future__ import annotations

import json

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.diagnostics import (
    get_diagnostics_for_config_entry,
)
from pytest_homeassistant_custom_component.typing import ClientSessionGenerator
from syrupy.assertion import SnapshotAssertion

from .conftest import Library


@pytest.mark.parametrize("working", [True, False])
async def test_reports_counts_without_personal_details(
    hass: HomeAssistant,
    setup,
    library: Library,
    entry: MockConfigEntry,
    hass_client: ClientSessionGenerator,
    snapshot: SnapshotAssertion,
    working: bool,
) -> None:
    if not working:
        library.respond(status=500)
    await setup(entry)

    result = await get_diagnostics_for_config_entry(hass, hass_client, entry)

    assert result == snapshot
    dumped = json.dumps(result).lower()
    for private in ("private", "card1", "secret", "example.org", "1.5"):
        assert private not in dumped
