"""Stub out homeassistant before any integration module is imported."""

import sys
import types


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


class _SensorEntityDescription:
    def __init_subclass__(cls, **kwargs):
        pass


_add("homeassistant")
_add("homeassistant.config_entries", ConfigEntry=object, ConfigFlow=_ConfigFlow)
sys.modules["homeassistant.config_entries"].ConfigFlowResult = dict
_add("homeassistant.core", HomeAssistant=object, ServiceCall=object)
_add(
    "homeassistant.exceptions",
    ConfigEntryAuthFailed=type("ConfigEntryAuthFailed", (Exception,), {}),
)
_add("homeassistant.helpers")
_add("homeassistant.helpers.device_registry", DeviceInfo=dict)
_add("homeassistant.helpers.entity_platform", AddEntitiesCallback=object)
_add(
    "homeassistant.helpers.update_coordinator",
    CoordinatorEntity=_CoordinatorEntity,
    DataUpdateCoordinator=_DataUpdateCoordinator,
    UpdateFailed=type("UpdateFailed", (Exception,), {}),
)
_add("homeassistant.components")
_add(
    "homeassistant.components.calendar",
    CalendarEntity=type("CalendarEntity", (), {}),
    CalendarEvent=dict,
)
_add("voluptuous", Schema=lambda schema: schema, Required=lambda key, **kwargs: key)
