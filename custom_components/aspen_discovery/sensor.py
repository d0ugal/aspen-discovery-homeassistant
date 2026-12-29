"""Sensor platform for the Aspen Discovery integration."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType
from homeassistant.util import dt as dt_util

from .coordinator import AspenDiscoveryConfigEntry, AspenDiscoveryCoordinator
from .entity import AspenDiscoveryEntity

# The coordinator does the fetching.
PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class AspenSensorEntityDescription(SensorEntityDescription):
    """A sensor for one of the numbers in the account summary."""

    summary_key: str


SENSOR_DESCRIPTIONS: tuple[AspenSensorEntityDescription, ...] = (
    AspenSensorEntityDescription(
        key="checked_out",
        translation_key="checked_out",
        state_class=SensorStateClass.MEASUREMENT,
        summary_key="numCheckedOut",
    ),
    AspenSensorEntityDescription(
        key="overdue",
        translation_key="overdue",
        state_class=SensorStateClass.MEASUREMENT,
        summary_key="numOverdue",
    ),
    AspenSensorEntityDescription(
        key="holds_ready",
        translation_key="holds_ready",
        state_class=SensorStateClass.MEASUREMENT,
        summary_key="numAvailableHolds",
    ),
    AspenSensorEntityDescription(
        key="holds_waiting",
        translation_key="holds_waiting",
        state_class=SensorStateClass.MEASUREMENT,
        summary_key="numUnavailableHolds",
    ),
    AspenSensorEntityDescription(
        key="fines",
        translation_key="fines",
        state_class=SensorStateClass.MEASUREMENT,
        summary_key="totalFines",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AspenDiscoveryConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            *(SummarySensor(coordinator, description) for description in SENSOR_DESCRIPTIONS),
            NextDueSensor(coordinator, "next_due"),
        ]
    )


class SummarySensor(AspenDiscoveryEntity, SensorEntity):
    """One of the numbers in the account summary."""

    entity_description: AspenSensorEntityDescription

    def __init__(
        self, coordinator: AspenDiscoveryCoordinator, description: AspenSensorEntityDescription
    ) -> None:
        """Set up the sensor from its description."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> StateType:
        """Return the number, if the library provides it."""
        if not self.coordinator.data:
            return None
        value: StateType = self.coordinator.data.summary.get(self.entity_description.summary_key)
        return value


class NextDueSensor(AspenDiscoveryEntity, SensorEntity):
    """When something is next due back, or was if it is overdue.

    What people read is private, so this only says how many items, not which.
    """

    _attr_translation_key = "next_due"
    _attr_device_class = SensorDeviceClass.DATE

    @property
    def available(self) -> bool:
        """Return whether the library listed the checkouts."""
        return super().available and self.coordinator.data.checkouts is not None

    @property
    def native_value(self) -> date | None:
        """Return the earliest due date."""
        return min(self._due_dates(), default=None)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return how much is due then, and how soon it is."""
        due = self.native_value
        if due is None:
            return {}
        return {
            "items": self._due_dates().count(due),
            "days_until": (due - dt_util.now().date()).days,
        }

    def _due_dates(self) -> list[date]:
        data = self.coordinator.data
        return [checkout.due for checkout in (data.checkouts if data else None) or []]
