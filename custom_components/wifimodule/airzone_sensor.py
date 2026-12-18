"""Native AirQ readings from the independently configured Airzone connection."""

import hashlib
import re

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, UnitOfRatio
from homeassistant.core import callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN

KINDS = {
    "co2": (SensorDeviceClass.CO2, UnitOfRatio.PARTS_PER_MILLION),
    "tvoc": (
        SensorDeviceClass.VOLATILE_ORGANIC_COMPOUNDS_PARTS,
        UnitOfRatio.PARTS_PER_BILLION,
    ),
    "humidity": (SensorDeviceClass.HUMIDITY, PERCENTAGE),
}


def _device_identity(hass, entry, installation, device):
    """Keep legacy Jeremias identifiers for the same discovered AirQ.

    Only consult devices already owned by this Jeremias entry; the old
    source entry ID is an opaque part of our historical unique ID.
    """
    prefix = f"airq_{entry.data['building_id']}_"
    digest = hashlib.sha256(f"{installation}\0{device}".encode()).hexdigest()
    identity = f"{prefix}cloud_{digest}"
    registry = dr.async_get(hass)
    identifiers = {
        identifier
        for item in dr.async_entries_for_config_entry(registry, entry.entry_id)
        for domain, identifier in item.identifiers
        if domain == DOMAIN
    }
    if identity in identifiers:
        return identity
    legacy = {
        identifier
        for identifier in identifiers
        if re.fullmatch(
            re.escape(prefix) + r"[0-9A-Za-z]{26,32}_" + re.escape(device),
            identifier,
        )
    }
    return next(iter(legacy)) if len(legacy) == 1 else identity


async def async_setup_airq(hass, entry, async_add_entities):
    coordinator = entry.runtime_data.airq
    if coordinator is None:
        return
    known = set()

    @callback
    def discover():
        added = []
        for device in coordinator.data or {}:
            if device not in known:
                known.add(device)
                identity = _device_identity(
                    hass, entry, coordinator.installation, device
                )
                added.extend(
                    AirQSensor(coordinator, device, kind, identity) for kind in KINDS
                )
        if added:
            async_add_entities(added)

    entry.async_on_unload(coordinator.async_add_listener(discover))
    # A slow or unreachable Airzone must never delay WifiModule entry setup.
    entry.async_create_background_task(
        hass, coordinator.async_request_refresh(), "Jeremias AirQ discovery"
    )
    discover()


class AirQSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator, key, kind, device_id):
        super().__init__(coordinator)
        self.key, self.kind = key, kind
        self._attr_unique_id = f"{device_id}_{kind}"
        self._attr_translation_key = f"airq_{kind}"
        self._attr_device_class, self._attr_native_unit_of_measurement = KINDS[kind]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device_id)},
            name=coordinator.data[key]["name"],
            manufacturer="Airzone",
            model="AirQ",
        )

    @property
    def available(self):
        return super().available and self.native_value is not None

    @property
    def native_value(self):
        return (
            (self.coordinator.data or {})
            .get(self.key, {})
            .get("values", {})
            .get(self.kind)
        )
