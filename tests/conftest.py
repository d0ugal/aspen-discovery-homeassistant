"""Stub out homeassistant before any integration module is imported."""

import sys
import types
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, timezone

# Behind UTC, where mixing up time zones gives the previous day.
LOCAL_TIME_ZONE = timezone(timedelta(hours=-5))


def _add(name: str, **attrs) -> None:
    mod = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(mod, key, value)
    sys.modules[name] = mod
    parent, _, child = name.rpartition(".")
    if parent:
        setattr(sys.modules[parent], child, mod)


class _Generic:
    def __class_getitem__(cls, item):
        return cls


class _DataUpdateCoordinator(_Generic):
    def __init__(self, hass, logger, *, name, update_interval, config_entry=None):
        self.hass = hass
        self.update_interval = update_interval
        self.config_entry = config_entry
        self.data = None
        self.last_update_success = True


class _CoordinatorEntity(_Generic):
    def __init__(self, coordinator):
        self.coordinator = coordinator

    @property
    def available(self):
        return self.coordinator.last_update_success


class _ConfigFlow:
    def __init_subclass__(cls, **kwargs):
        pass


@dataclass(frozen=True, kw_only=True)
class _SensorEntityDescription:
    key: str
    name: str | None = None
    icon: str | None = None
    native_unit_of_measurement: str | None = None
    state_class: str | None = None


_add("homeassistant")
_add("homeassistant.config_entries", ConfigEntry=object, ConfigFlow=_ConfigFlow)
sys.modules["homeassistant.config_entries"].ConfigFlowResult = dict
_add(
    "homeassistant.core",
    HomeAssistant=object,
    ServiceCall=object,
    ServiceResponse=object,
    SupportsResponse=types.SimpleNamespace(OPTIONAL="optional"),
)
_add(
    "homeassistant.exceptions",
    ConfigEntryAuthFailed=type("ConfigEntryAuthFailed", (Exception,), {}),
    HomeAssistantError=type("HomeAssistantError", (Exception,), {}),
    ServiceValidationError=type("ServiceValidationError", (Exception,), {}),
)
_add("homeassistant.helpers")
_add("homeassistant.helpers.device_registry", DeviceInfo=dict)
_add(
    "homeassistant.helpers.issue_registry",
    IssueSeverity=types.SimpleNamespace(WARNING="warning"),
    async_create_issue=lambda *args, **kwargs: None,
    async_delete_issue=lambda *args, **kwargs: None,
)
_add("homeassistant.helpers.entity_platform", AddEntitiesCallback=object)
_add(
    "homeassistant.helpers.update_coordinator",
    CoordinatorEntity=_CoordinatorEntity,
    DataUpdateCoordinator=_DataUpdateCoordinator,
    UpdateFailed=type("UpdateFailed", (Exception,), {}),
)
_add("homeassistant.util")
_add(
    "homeassistant.util.dt",
    now=lambda: datetime.now(LOCAL_TIME_ZONE),
    as_local=lambda value: value.astimezone(LOCAL_TIME_ZONE),
    utc_from_timestamp=lambda timestamp: datetime.fromtimestamp(timestamp, UTC),
)
_add("homeassistant.components")
_add(
    "homeassistant.components.calendar",
    CalendarEntity=type("CalendarEntity", (), {}),
    CalendarEvent=dict,
)
_add(
    "homeassistant.components.sensor",
    SensorEntity=type("SensorEntity", (), {}),
    SensorEntityDescription=_SensorEntityDescription,
    SensorStateClass=types.SimpleNamespace(MEASUREMENT="measurement"),
)
_add(
    "voluptuous",
    Schema=lambda schema: schema,
    Optional=lambda key, **kwargs: key,
    Required=lambda key, **kwargs: key,
)
