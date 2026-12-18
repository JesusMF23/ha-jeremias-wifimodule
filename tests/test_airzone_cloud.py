"""Independent Airzone connection, exercised over disposable HTTP."""

import pytest
from aiohttp import ClientSession, web

from custom_components.wifimodule import airzone_api
from custom_components.wifimodule.airzone_api import (
    AirzoneApi,
    AirzoneAuthError,
    AirzoneRateLimited,
)

STATUS = {
    "aq_co2": 650,
    "aq_tvoc": 150,
    "humidity": 48,
    "isConnected": True,
    "ws_connected": True,
    "aq_measuring": True,
}


@pytest.fixture
async def cloud(monkeypatch):
    state = {"calls": [], "tokens": set(), "status": dict(STATUS), "limit": False}

    async def handle(request):
        path = request.path.removeprefix("/api/v1/")
        token = request.headers.get("Authorization")
        state["calls"].append((request.method, path, token))
        if path == "auth/login":
            assert request.method == "POST"
            body = await request.json()
            if body != {"email": "test@example.invalid", "password": "test-only"}:
                return web.Response(status=401)
            identity = str(len(state["calls"]))
            state["tokens"].add("Bearer " + identity)
            return web.json_response({"token": identity, "refreshToken": identity})
        if path.startswith("auth/refreshToken/"):
            identity = path.rsplit("/", 1)[-1]
            if token != "Bearer " + identity:
                return web.Response(status=401)
            state["tokens"].discard(token)
            state["tokens"].add(token + "-new")
            return web.json_response(
                {"token": identity + "-new", "refreshToken": identity}
            )
        if state["limit"]:
            return web.Response(status=429, headers={"Retry-After": "600"})
        if token not in state["tokens"]:
            return web.Response(status=401)
        if path == "installations":
            return web.json_response(
                {
                    "installations": [
                        {"installation_id": "home", "name": "Home"},
                        {"installation_id": "office", "name": "Office"},
                    ]
                }
            )
        if path == "installations/home":
            return web.json_response(
                {
                    "groups": [
                        {
                            "devices": [
                                {
                                    "device_id": "aq1",
                                    "type": "az_airqsensor",
                                    "ws_id": "ws",
                                    "meta": {"system_number": 1, "zone_number": 1},
                                },
                                {
                                    "device_id": "zone1",
                                    "type": "az_zone",
                                    "ws_id": "ws",
                                    "name": "Bedroom",
                                    "meta": {"system_number": 1, "zone_number": 1},
                                },
                                {"device_id": "hvac", "type": "az_system"},
                            ]
                        }
                    ]
                }
            )
        if path == "devices/aq1/status":
            assert request.query["installation_id"] == "home"
            return web.json_response(state["status"])
        raise AssertionError(path)

    app = web.Application()
    app.router.add_route("*", "/api/v1/{tail:.*}", handle)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]
    monkeypatch.setattr(airzone_api, "BASE_URL", f"http://127.0.0.1:{port}/api/v1/")
    monkeypatch.setattr(airzone_api, "REQUEST_SPACING", 0)
    try:
        yield state
    finally:
        await runner.cleanup()


async def test_read_only_discovery_and_fresh_gases(cloud):
    async with ClientSession() as session:
        api = AirzoneApi(session, "test@example.invalid", "test-only")
        assert await api.installations() == {"home": "Home", "office": "Office"}
        assert await api.devices("home") == {"aq1": "AirQ Bedroom"}
        assert await api.status("home", "aq1") == STATUS
        cloud["status"]["aq_co2"] = 900
        assert (await api.status("home", "aq1"))["aq_co2"] == 900
        assert [path for _, path, _ in cloud["calls"]] == [
            "auth/login",
            "installations",
            "installations/home",
            "devices/aq1/status",
            "devices/aq1/status",
        ]


async def test_separate_clients_refresh_and_rate_limit_without_cross_session_access(
    cloud,
):
    async with ClientSession() as first, ClientSession() as second:
        own = AirzoneApi(first, "test@example.invalid", "test-only")
        other = AirzoneApi(second, "test@example.invalid", "test-only")
        await own.installations()
        await other.installations()
        first_token, second_token = cloud["tokens"]
        assert first_token != second_token
        cloud["tokens"].discard(cloud["calls"][1][2])
        assert await own.status("home", "aq1") == STATUS
        assert await other.status("home", "aq1") == STATUS
        assert (
            sum(path.startswith("auth/refreshToken/") for _, path, _ in cloud["calls"])
            == 1
        )
        cloud["limit"] = True
        with pytest.raises(AirzoneRateLimited):
            await own.status("home", "aq1")
        count = len(cloud["calls"])
        with pytest.raises(AirzoneRateLimited):
            await own.status("home", "aq1")
        assert len(cloud["calls"]) == count


async def test_invalid_credentials_do_not_retry_every_poll(cloud):
    async with ClientSession() as session:
        api = AirzoneApi(session, "test@example.invalid", "bad")
        for _ in range(2):
            with pytest.raises(AirzoneAuthError):
                await api.installations()
        assert len(cloud["calls"]) == 1


async def test_rate_limit_backoff_is_not_shared_with_independent_client(cloud):
    async with ClientSession() as first, ClientSession() as second:
        own = AirzoneApi(first, "test@example.invalid", "test-only")
        other = AirzoneApi(second, "test@example.invalid", "test-only")
        await own.installations()
        await other.installations()
        cloud["limit"] = True
        with pytest.raises(AirzoneRateLimited):
            await own.status("home", "aq1")
        cloud["limit"] = False
        assert await other.status("home", "aq1") == STATUS
        with pytest.raises(AirzoneRateLimited):
            await own.status("home", "aq1")
