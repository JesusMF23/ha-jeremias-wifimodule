"""Timezone resolution stays async while persisted entries keep their names."""

from types import MappingProxyType
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.config_entries import ConfigEntries, ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.util import dt as dt_util

from custom_components.wifimodule import async_setup_entry
from custom_components.wifimodule.config_flow import WifiModuleConfigFlow


@pytest.fixture
async def setup_entry(tmp_path):
    hass = HomeAssistant(str(tmp_path))
    hass.config_entries = ConfigEntries(hass, {})
    hass.data["wifimodule"] = {"entries": {}}
    entry = ConfigEntry(
        domain="wifimodule",
        title="Test",
        version=2,
        minor_version=1,
        data={
            "username": "test@example.invalid",
            "password": "test-only",
            "building_id": 1,
            "unit_ids": [2],
        },
        options={},
        source="user",
        unique_id="1",
        discovery_keys=MappingProxyType({}),
        subentries_data=[],
    )
    with patch.object(hass.config_entries, "async_setup", return_value=True):
        await hass.config_entries.async_add(entry)
    entry._async_set_state(hass, ConfigEntryState.SETUP_IN_PROGRESS, None)
    api = AsyncMock()
    status_reads = 0

    async def read(endpoint, key):
        nonlocal status_reads
        if key == "status":
            status_reads += 1
        return {
            "buildings": [{"id": 1, "tz": "Europe/Madrid"}],
            "status": [
                {
                    "id": 1,
                    "name": "Test",
                    "manual_active": False,
                    "units": [
                        {
                            "id": 2,
                            "status": "pwr:1,spe:4,byp:0,moa:0,err:0,bst:0",
                            "last_comm": f"2026-03-29 03:00:{status_reads:02d}",
                        }
                    ],
                }
            ],
            "profiles": [{"id": 10, "name": "Test"}],
        }[key]

    api.read.side_effect = read
    with (
        patch("custom_components.wifimodule.async_create_clientsession"),
        patch("custom_components.wifimodule.WifiModuleApi", return_value=api),
        patch.object(hass.config_entries, "async_forward_entry_setups"),
    ):
        try:
            yield hass, entry, api
        finally:
            if coordinator := hass.data["wifimodule"]["entries"].get(entry.entry_id):
                await coordinator.automatic.stop()
                await coordinator.async_shutdown()
            await hass.async_stop()


@pytest.mark.parametrize("stored", [None, "Europe/Madrid"])
async def test_setup_resolves_saved_and_discovered_timezone_asynchronously(
    setup_entry, stored
):
    hass, entry, _ = setup_entry
    hass.config_entries.async_update_entry(
        entry, data={**entry.data, "timezone": stored}
    )
    with patch.object(
        dt_util, "async_get_time_zone", wraps=dt_util.async_get_time_zone
    ) as resolve:
        assert await async_setup_entry(hass, entry)
    resolve.assert_awaited_once_with("Europe/Madrid")
    assert entry.data["timezone"] == "Europe/Madrid"
    controller = entry.runtime_data.controller
    # A timed return uses the resolved zone, including the spring DST jump.
    await controller.control(
        speed=0,
        bypass=False,
        mode="manual",
        _expires_at="2026-03-29T01:30:00+00:00",
    )
    assert controller.last_control["switch"] == "2026-03-29 03:30"


@pytest.mark.parametrize(
    "options",
    [{}, {"automatic": {"enabled": False, "reason": "manual"}}],
)
async def test_setup_and_fresh_heartbeat_do_not_take_unsolicited_manual_control(
    setup_entry, options
):
    hass, entry, api = setup_entry
    hass.config_entries.async_update_entry(entry, options=options)
    assert await async_setup_entry(hass, entry)
    coordinator = entry.runtime_data
    await coordinator.automatic.tick(0)
    assert not coordinator.controller.ready
    await coordinator.async_refresh()
    assert coordinator.controller.ready
    assert coordinator.automatic.snapshot["actual_speed"] == 4
    await coordinator.automatic.tick(10)
    await coordinator.automatic.tick(20)
    api.write.assert_not_awaited()
    assert not coordinator.automatic.manual_control.active
    assert coordinator.automatic.mode == "schedule"


@pytest.mark.parametrize("speed", [0, 3])
async def test_setup_restores_only_the_saved_manual_speed(setup_entry, speed):
    hass, entry, api = setup_entry
    hass.config_entries.async_update_entry(
        entry, options={"automatic": {"manual": {"active": True, "speed": speed}}}
    )
    assert await async_setup_entry(hass, entry)
    coordinator = entry.runtime_data
    await coordinator.automatic.tick(0)
    api.write.assert_not_awaited()
    await coordinator.async_refresh()
    await coordinator.automatic.tick(10)
    api.write.assert_awaited_once()
    endpoint, payload = api.write.call_args.args
    assert endpoint == "unit-config"
    assert payload["speed"] == speed and payload["switch"] == "never"


@pytest.mark.parametrize("stored", [None, "Unknown/Timezone", "", 42])
async def test_unknown_timezone_retries_setup_without_registering_controller(
    setup_entry, stored
):
    hass, entry, api = setup_entry
    hass.config_entries.async_update_entry(
        entry, data={**entry.data, "timezone": stored}
    )
    api.read.side_effect = None
    api.read.return_value = [{"id": 1, "tz": "Unknown/Timezone"}]
    with pytest.raises(ConfigEntryNotReady, match="Building timezone unavailable"):
        await async_setup_entry(hass, entry)
    assert entry.entry_id not in hass.data["wifimodule"]["entries"]
    assert entry.data["timezone"] == stored
    api.write.assert_not_awaited()


async def test_discovery_resolves_timezone_asynchronously_and_keeps_name():
    flow = WifiModuleConfigFlow()
    flow._credentials = {"username": "test@example.invalid", "password": "test-only"}
    flow._status = [{"id": 1, "name": "Test", "units": [{"id": 2, "status": "spe:2"}]}]
    flow._buildings = [{"id": 1, "tz": "Europe/Madrid"}]
    with patch.object(
        dt_util, "async_get_time_zone", wraps=dt_util.async_get_time_zone
    ) as resolve:
        data = await flow._async_data(1)
    resolve.assert_awaited_once_with("Europe/Madrid")
    assert data["timezone"] == "Europe/Madrid"
    assert data["unit_ids"] == [2]


async def test_optional_airzone_uses_separate_session_and_unloads_after_failure(
    setup_entry,
    monkeypatch,
):
    monkeypatch.setattr(
        "custom_components.wifimodule.airzone_coordinator.POLL_SECONDS", 0
    )
    from custom_components.wifimodule import async_unload_entry
    from custom_components.wifimodule.airzone_api import AirzoneError
    from custom_components.wifimodule.airzone_sensor import async_setup_airq

    hass, entry, _ = setup_entry
    hass.config_entries.async_update_entry(
        entry,
        options={
            "airzone": {
                "username": "airzone@example.invalid",
                "password": "airzone-test-only",
                "installation_id": "home",
            }
        },
    )
    from unittest.mock import Mock

    wifi_session, airzone_session = Mock(), Mock()
    airzone_api = Mock(
        devices=AsyncMock(side_effect=AirzoneError("offline")), session=airzone_session
    )
    with (
        patch(
            "custom_components.wifimodule.async_create_clientsession",
            side_effect=[wifi_session, airzone_session],
        ),
        patch(
            "custom_components.wifimodule.AirzoneApi", return_value=airzone_api
        ) as client,
        patch.object(hass.config_entries, "async_unload_platforms", return_value=True),
    ):
        assert await async_setup_entry(hass, entry)
        coordinator = entry.runtime_data
        client.assert_called_once_with(
            airzone_session, "airzone@example.invalid", "airzone-test-only"
        )
        await async_setup_airq(hass, entry, Mock())
        await coordinator.airq.async_refresh()
        assert not coordinator.airq.last_update_success
        assert coordinator.last_update_success
        assert await async_unload_entry(hass, entry)
        # HA invokes registered unload callbacks after the platform unload.
        await entry._async_process_on_unload(hass)
        airzone_session.detach.assert_called_once()
        wifi_session.detach.assert_not_called()
        await coordinator.async_shutdown()
