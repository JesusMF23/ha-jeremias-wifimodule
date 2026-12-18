"""Optional AirQ coordinator owned by one Jeremias configuration entry."""

import asyncio
import logging
from datetime import timedelta
from math import isfinite
from time import monotonic

from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .airzone_api import AirzoneAuthError, AirzoneError, AirzoneRateLimited

_LOGGER = logging.getLogger(__name__)
POLL_SECONDS = 60
DISCOVERY_SECONDS = 900
FIELDS = {
    "co2": ("aq_co2", 250, 100000),
    "tvoc": ("aq_tvoc", 0, 1000000),
    "humidity": ("humidity", 0, 100),
}


def extract_values(status):
    """Never infer gases from the categorical AQI or reuse an earlier response."""
    if not isinstance(status, dict) or not all(
        status.get(flag) is True
        for flag in ("isConnected", "ws_connected", "aq_measuring")
    ):
        return {}
    values = {}
    for kind, (field, low, high) in FIELDS.items():
        raw = status.get(field)
        values[kind] = (
            raw
            if isinstance(raw, (int, float))
            and not isinstance(raw, bool)
            and isfinite(raw)
            and low <= raw <= high
            else None
        )
    return values


class AirQCoordinator(DataUpdateCoordinator):
    """Discover and poll only the selected installation using our own client."""

    def __init__(self, hass, api, installation):
        super().__init__(
            hass,
            _LOGGER,
            name="Jeremias AirQ",
            config_entry=None,
            update_interval=timedelta(seconds=POLL_SECONDS),
            request_refresh_debouncer=Debouncer(
                hass, _LOGGER, cooldown=POLL_SECONDS, immediate=True
            ),
        )
        self.api = api
        self.installation = installation
        self.data = {}
        self._devices = {}
        self._discover_at = 0
        self._poll_after = 0
        self._pending = None
        self._closed = False

    async def _async_update_data(self):
        self._pending = asyncio.current_task()
        try:
            # Even explicit HA refresh requests respect the polling interval.
            await asyncio.sleep(max(0, self._poll_after - monotonic()))
            if monotonic() >= self._discover_at:
                self._devices = await self.api.devices(self.installation)
                self._discover_at = monotonic() + DISCOVERY_SECONDS
            readings = {}
            for device, name in self._devices.items():
                try:
                    values = extract_values(
                        await self.api.status(self.installation, device)
                    )
                except AirzoneAuthError, AirzoneRateLimited:
                    raise
                except AirzoneError:
                    values = {}
                readings[device] = {"name": name, "values": values}
            return readings
        except AirzoneError:
            raise UpdateFailed("Airzone measurements unavailable") from None
        finally:
            self._poll_after = monotonic() + POLL_SECONDS
            self._pending = None

    async def async_shutdown(self):
        if self._closed:
            return
        self._closed = True
        await super().async_shutdown()
        if self._pending and self._pending is not asyncio.current_task():
            self._pending.cancel()
            await asyncio.gather(self._pending, return_exceptions=True)
        self.api.session.detach()
