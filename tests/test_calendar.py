"""Unit tests for due dates."""

from datetime import UTC, date, datetime

import pytest

from custom_components.aspen_discovery.calendar import _checkout_to_event


# The stubbed local time zone is five hours behind UTC.
@pytest.mark.parametrize(
    ("due", "expected"),
    [
        (date(2099, 5, 4), date(2099, 5, 4)),
        (datetime(2099, 5, 5, 4, 59, tzinfo=UTC).timestamp(), date(2099, 5, 4)),
        (str(int(datetime(2099, 5, 5, 5, 0, tzinfo=UTC).timestamp())), date(2099, 5, 5)),
    ],
    ids=["web page date", "API timestamp before midnight", "API timestamp at midnight"],
)
def test_due_date_is_the_local_date(due, expected):
    assert _checkout_to_event({"title": "Book", "dueDate": due})["start"] == expected
