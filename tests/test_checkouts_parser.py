"""Unit tests for reading checkouts from the catalogue's HTML."""

import calendar
from datetime import datetime

from custom_components.aspen_discovery.api import _CheckoutsParser


def _checkout(title, due, css=""):
    return f"""
    <div class="result row {css}">
      <input type="checkbox"><img src="cover.png">
      <div><span class="result-title notranslate">{title}</span></div>
      <div class="row">
        <div class="result-label">Checked Out</div><div class="result-value">Apr 1, 2025</div>
      </div>
      <div class="row">
        <div class="result-label">Due</div><div class="result-value">{due}</div>
      </div>
    </div>"""


def _parse(html):
    parser = _CheckoutsParser()
    parser.feed(html)
    return parser.results


def test_reads_title_due_date_and_overdue():
    results = _parse(
        _checkout("Book One", "May  4, 2025") + _checkout("Book Two", "Apr 2, 2025", "bg-overdue")
    )

    assert results == [
        {
            "title": "Book One",
            "dueDate": calendar.timegm(datetime(2025, 5, 4).timetuple()),
            "overdue": False,
        },
        {
            "title": "Book Two",
            "dueDate": calendar.timegm(datetime(2025, 4, 2).timetuple()),
            "overdue": True,
        },
    ]


def test_skips_checkouts_without_a_readable_due_date():
    assert _parse(_checkout("Book One", "Unknown")) == []


def test_no_checkouts():
    assert _parse("<div>You do not have any titles checked out</div>") == []
