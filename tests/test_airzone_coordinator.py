"""AirQ availability, discovery, isolation, lifecycle and configuration."""

import asyncio
from unittest.mock import AsyncMock, Mock, patch

from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from custom_components.wifimodule.airzone_api import AirzoneAuthError, AirzoneError
from custom_components.wifimodule.airzone_coordinator import (
    AirQCoordinator,
    extract_values,
)
from custom_components.wifimodule.airzone_sensor import (
    AirQSensor,
    _device_identity,
    async_setup_airq,
)
from custom_components.wifimodule.options_flow import WifiModuleOptionsFlow
from tests.test_airzone_cloud import STATUS
from tests.test_automatic_ha import setup


def test_measurements_require_connected_measuring_device_and_valid_ranges():
    assert extract_values(STATUS) == {"co2": 650, "tvoc": 150, "humidity": 48}
    assert extract_values({**STATUS, "aq_co2": None, "aq_co2_score": 90})["co2"] is None
    assert extract_values({**STATUS, "aq_tvoc": float("nan")})["tvoc"] is None
    assert extract_values({**STATUS, "humidity": 110})["humidity"] is None
    assert extract_values({**STATUS, "aq_co2": True})["co2"] is None
    for flag in ("isConnected", "ws_connected", "aq_measuring"):
        assert not extract_values({**STATUS, flag: False})
        assert not extract_values({k: v for k, v in STATUS.items() if k != flag})
    assert not extract_values({"aq_score": 85, "aq_quality": "good"})


async def test_poll_failure_isolated_and_fresh_reads_recover(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "custom_components.wifimodule.airzone_coordinator.POLL_SECONDS", 0
    )
    hass, entry, wifi = setup(tmp_path)
    api = Mock(
        devices=AsyncMock(
            return_value={"aq1": "AirQ Bedroom", "aq2": "AirQ Living room"}
        )
    )

    async def status(_installation, device):
        if device == "aq2":
            raise AirzoneError("offline")
        return STATUS

    api.status = AsyncMock(side_effect=status)
    airq = AirQCoordinator(hass, api, "home")
    try:
        # Discovery needs no access to ANY other integration's entries.
        with patch.object(
            hass.config_entries, "async_entries", side_effect=AssertionError
        ):
            await airq.async_refresh()
        first = AirQSensor(airq, "aq1", "co2", "first")
        second = AirQSensor(airq, "aq2", "tvoc", "second")
        assert first.available and first.native_value == 650
        assert first.native_unit_of_measurement == "ppm"
        assert not second.available
        api.status.side_effect = AirzoneAuthError("rejected")
        await airq.async_refresh()
        assert not first.available and wifi.last_update_success
        api.status.side_effect = None
        api.status.return_value = {**STATUS, "aq_co2": 900}
        await airq.async_refresh()
        assert first.available and first.native_value == 900
        assert second.available and second.native_value == 150
        api.devices.assert_awaited_once_with("home")
    finally:
        await airq.async_shutdown()
        await wifi.async_shutdown()
        await hass.async_stop()
    api.session.detach.assert_called_once()


async def test_shutdown_cancels_pending_request_before_detaching_session(tmp_path):
    hass, entry, wifi = setup(tmp_path)
    api = Mock(devices=AsyncMock(return_value={"aq1": "AirQ"}))
    started = asyncio.Event()
    cancelled = asyncio.Event()

    async def status(*args):
        started.set()
        try:
            await asyncio.Event().wait()
        finally:
            cancelled.set()

    api.status = AsyncMock(side_effect=status)
    airq = AirQCoordinator(hass, api, "home")
    task = asyncio.create_task(airq.async_refresh())
    await started.wait()
    await airq.async_shutdown()
    await asyncio.gather(task, return_exceptions=True)
    await airq.async_shutdown()
    assert cancelled.is_set()
    api.session.detach.assert_called_once()
    await wifi.async_shutdown()
    await hass.async_stop()


async def test_disabled_connection_has_no_discovery(tmp_path):
    hass, entry, wifi = setup(tmp_path)
    wifi.airq = None
    added = Mock()
    await async_setup_airq(hass, entry, added)
    added.assert_not_called()
    await wifi.async_shutdown()
    await hass.async_stop()


async def test_legacy_device_identity_keeps_entity_ids_and_names(tmp_path):
    hass, entry, wifi = setup(tmp_path)
    try:
        await hass.config_entries.async_initialize()
        with patch.object(hass.config_entries, "async_setup", return_value=True):
            await hass.config_entries.async_add(entry)
        if hasattr(dr, "async_setup"):
            dr.async_setup(hass)
        await dr.async_load(hass, load_empty=True)
        await er.async_load(hass, load_empty=True)
        registry = dr.async_get(hass)
        legacy = "airq_1_01ABCDEFGH1234567890ABCDEF_aq1"
        device = registry.async_get_or_create(
            config_entry_id=entry.entry_id,
            identifiers={("wifimodule", legacy)},
            name="AirQ Bedroom",
        )
        registry.async_update_device(device.id, name_by_user="Bedroom renamed")
        entities = er.async_get(hass)
        entity = entities.async_get_or_create(
            "sensor",
            "wifimodule",
            legacy + "_co2",
            config_entry=entry,
            device_id=device.id,
            suggested_object_id="bedroom_co2",
        )
        identity = _device_identity(hass, entry, "home", "aq1")
        assert identity == legacy
        assert (
            entities.async_get_entity_id("sensor", "wifimodule", identity + "_co2")
            == entity.entity_id
        )
        assert registry.async_get(device.id).name_by_user == "Bedroom renamed"
        assert _device_identity(hass, entry, "home", "aq2") != legacy
    finally:
        await wifi.async_shutdown()
        await hass.async_stop()


async def test_airzone_options_password_selector_and_explicit_installation(tmp_path):
    hass, entry, wifi = setup(tmp_path)
    await hass.config_entries.async_initialize()
    with patch.object(hass.config_entries, "async_setup", return_value=True):
        await hass.config_entries.async_add(entry)
    flow = WifiModuleOptionsFlow()
    flow.hass = hass
    session = Mock()
    api = Mock(
        installations=AsyncMock(return_value={"home": "Home", "office": "Office"})
    )
    try:
        with (
            patch.object(type(flow), "config_entry", property(lambda _: entry)),
            patch(
                "custom_components.wifimodule.options_flow.async_create_clientsession",
                return_value=session,
            ),
            patch(
                "custom_components.wifimodule.options_flow.AirzoneApi", return_value=api
            ),
        ):
            menu = await flow.async_step_init()
            assert menu["menu_options"] == ["regulation", "airzone"]
            form = await flow.async_step_airzone()
            field = next(
                v for k, v in form["data_schema"].schema.items() if str(k) == "password"
            )
            assert field.config["type"] == "password"
            discovery = await flow.async_step_airzone(
                {"username": "test@example.invalid", "password": "test-only"}
            )
            assert discovery["step_id"] == "airzone_installation"
            assert not entry.options.get("airzone")
            invalid = await flow.async_step_airzone_installation(
                {"installation_id": "foreign"}
            )
            assert invalid["errors"]
            result = await flow.async_step_airzone_installation(
                {"installation_id": "home"}
            )
            assert result["data"]["airzone"] == {
                "username": "test@example.invalid",
                "password": "test-only",
                "installation_id": "home",
            }
            assert flow.automatic_reload
            assert session.detach.call_count == 1
            hass.config_entries.async_update_entry(
                entry, options={**result["data"], "duration": 45}
            )
            result = await flow.async_step_airzone_disconnect({})
            assert result["data"] == {"duration": 45}
    finally:
        await wifi.async_shutdown()
        await hass.async_stop()


async def test_late_discovery_creates_entities_once_and_removed_device_unavailable(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(
        "custom_components.wifimodule.airzone_coordinator.POLL_SECONDS", 0
    )
    monkeypatch.setattr(
        "custom_components.wifimodule.airzone_coordinator.DISCOVERY_SECONDS", 0
    )
    hass, entry, wifi = setup(tmp_path)
    await hass.config_entries.async_initialize()
    with patch.object(hass.config_entries, "async_setup", return_value=True):
        await hass.config_entries.async_add(entry)
    api = Mock(
        devices=AsyncMock(return_value={}), status=AsyncMock(return_value=STATUS)
    )
    airq = wifi.airq = AirQCoordinator(hass, api, "home")
    added = Mock()
    try:
        if hasattr(dr, "async_setup"):
            dr.async_setup(hass)
        await dr.async_load(hass, load_empty=True)
        await er.async_load(hass, load_empty=True)
        await async_setup_airq(hass, entry, added)
        await airq.async_refresh()
        added.assert_not_called()
        api.devices.return_value = {"aq1": "AirQ Bedroom"}
        await airq.async_refresh()
        added.assert_called_once()
        entities = added.call_args.args[0]
        assert len(entities) == 3 and all(entity.available for entity in entities)
        await airq.async_refresh()
        added.assert_called_once()
        api.devices.return_value = {}
        await airq.async_refresh()
        assert not any(entity.available for entity in entities)
    finally:
        await airq.async_shutdown()
        await wifi.async_shutdown()
        await hass.async_stop()
