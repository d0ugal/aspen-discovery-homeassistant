"""Sensor platform for the Aspen Discovery integration."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType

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
        name="Books checked out",
        icon="mdi:book-open",
        native_unit_of_measurement="books",
        state_class=SensorStateClass.MEASUREMENT,
        summary_key="numCheckedOut",
    ),
    AspenSensorEntityDescription(
        key="overdue",
        name="Books overdue",
        icon="mdi:book-alert",
        native_unit_of_measurement="books",
        state_class=SensorStateClass.MEASUREMENT,
        summary_key="numOverdue",
    ),
    AspenSensorEntityDescription(
        key="holds_ready",
        name="Holds ready to collect",
        icon="mdi:book-check",
        native_unit_of_measurement="holds",
        state_class=SensorStateClass.MEASUREMENT,
        summary_key="numAvailableHolds",
    ),
    AspenSensorEntityDescription(
        key="holds_waiting",
        name="Holds waiting",
        icon="mdi:book-clock",
        native_unit_of_measurement="holds",
        state_class=SensorStateClass.MEASUREMENT,
        summary_key="numUnavailableHolds",
    ),
    AspenSensorEntityDescription(
        key="fines",
        name="Outstanding fines",
        icon="mdi:cash",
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
    async_add_entities(
        SummarySensor(entry.runtime_data, description) for description in SENSOR_DESCRIPTIONS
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
