"""Home Assistant only reads translations/ for custom integrations."""

from pathlib import Path

INTEGRATION = Path(__file__).parent.parent / "custom_components" / "aspen_discovery"


def test_english_translation_matches_strings():
    strings = (INTEGRATION / "strings.json").read_text()

    assert (INTEGRATION / "translations" / "en.json").read_text() == strings
