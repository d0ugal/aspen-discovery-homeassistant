"""Calendar platform for the Aspen Discovery integration."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .api import Checkout
from .coordinator import AspenDiscoveryConfigEntry
from .entity import AspenDiscoveryEntity

# The coordinator does the fetching.
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AspenDiscoveryConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the calendar."""
    async_add_entities([DueDatesCalendar(entry.runtime_data, "calendar")])


class DueDatesCalendar(AspenDiscoveryEntity, CalendarEntity):
    """When each item is due back."""

    _attr_translation_key = "due_dates"

    @property
    def available(self) -> bool:
        """Return whether the library listed the checkouts."""
        return super().available and self._checkouts is not None

    @property
    def event(self) -> CalendarEvent | None:
        """Return the item that is due first."""
        soonest = min(self._checkouts or [], key=lambda c: c.due, default=None)
        return _event(soonest) if soonest else None

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Return the items due between two dates."""
        return [
            _event(c)
            for c in self._checkouts or []
            if start_date.date() <= _shown_on(c) < end_date.date()
        ]

    @property
    def _checkouts(self) -> list[Checkout] | None:
        return self.coordinator.data.checkouts if self.coordinator.data else None


def _shown_on(checkout: Checkout) -> date:
    # Overdue items move to today, so that they stay in view.
    return max(checkout.due, dt_util.now().date())


def _event(checkout: Checkout) -> CalendarEvent:
    day = _shown_on(checkout)
    return CalendarEvent(
        start=day,
        end=day + timedelta(days=1),
        summary=checkout.title,
        description=checkout.author,
    )
