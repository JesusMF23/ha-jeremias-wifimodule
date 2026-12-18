"""Independent, read-only Airzone Cloud transport.

Protocol reference: https://github.com/Noltari/aioairzone-cloud (0.7.2).
Only authentication, installation discovery and AirQ status are supported.
"""

import asyncio
import json
from time import monotonic
from urllib.parse import quote

from aiohttp import ClientError, ClientTimeout

BASE_URL = "https://m.airzonecloud.com/api/v1/"
REQUEST_SPACING = 2
AUTH_BACKOFF = 900
RATE_BACKOFF = 300
REFRESH_SECONDS = 12 * 60 * 60
MAX_RESPONSE_BYTES = 1_000_000


class AirzoneError(Exception):
    """Sanitized Airzone transport or response error."""


class AirzoneAuthError(AirzoneError):
    """Airzone authentication failed."""


class AirzoneRateLimited(AirzoneError):
    """Airzone requested a pause in polling."""


def _identity(value):
    if type(value) is int:
        value = str(value)
    if (
        isinstance(value, str)
        and value
        and value not in (".", "..")
        and len(value) <= 256
    ):
        return value
    raise AirzoneError("Invalid Airzone identifier")


def _rows(data, key):
    rows = data.get(key)
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise AirzoneError("Invalid Airzone inventory")
    return rows


def _zone_key(row):
    # The API stores these coordinates in meta, config or the device itself.
    for source in (row.get("meta"), row.get("config"), row):
        if isinstance(source, dict) and "system_number" in source:
            ws = row.get("ws_id")
            system = source.get("system_number")
            zone = source.get("zone_number")
            if all(type(value) in (str, int) for value in (ws, system, zone)):
                return str(ws), str(system), str(zone)
            break
    return None


class AirzoneApi:
    """One explicitly configured account, own session and serialized requests."""

    def __init__(self, session, username, password):
        self.session = session
        self._username = username
        self._password = password
        self._token = None
        self._refresh_token = None
        self._refresh_at = 0
        self._next_request = 0
        self._blocked_until = 0
        self._blocked_error = AirzoneError
        self._lock = asyncio.Lock()

    def _block(self, seconds, error):
        self._blocked_until = monotonic() + seconds
        self._blocked_error = error

    async def _request(self, method, path, *, body=None, params=None):
        if monotonic() < self._blocked_until:
            raise self._blocked_error("Airzone retry delayed")
        await asyncio.sleep(max(0, self._next_request - monotonic()))
        self._next_request = monotonic() + REQUEST_SPACING
        headers = {"Accept": "application/json"}
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        try:
            async with self.session.request(
                method,
                BASE_URL + path,
                json=body,
                params=params,
                headers=headers,
                allow_redirects=False,
                timeout=ClientTimeout(total=15),
            ) as response:
                if response.status == 429:
                    retry = response.headers.get("Retry-After", "")
                    delay = (
                        int(retry)
                        if retry.isascii() and retry.isdigit() and len(retry) <= 9
                        else RATE_BACKOFF
                    )
                    self._block(max(RATE_BACKOFF, delay), AirzoneRateLimited)
                    raise AirzoneRateLimited("Airzone rate limit reached")
                if response.status == 401 or (
                    response.status in (400, 403, 422) and path.startswith("auth/")
                ):
                    raise AirzoneAuthError("Airzone authentication rejected")
                if response.status != 200:
                    raise AirzoneError("Airzone request failed")
                raw = bytearray()
                async for chunk in response.content.iter_chunked(16384):
                    raw.extend(chunk)
                    if len(raw) > MAX_RESPONSE_BYTES:
                        raise AirzoneError("Airzone response exceeds limit")
                result = json.loads(raw)
                if not isinstance(result, dict):
                    raise AirzoneError("Invalid Airzone response")
                return result
        except ClientError, TimeoutError, ValueError, UnicodeError:
            raise AirzoneError("Airzone connection or response failed") from None

    def _set_tokens(self, result):
        token, refresh = result.get("token"), result.get("refreshToken")
        if not all(
            isinstance(value, str) and value and len(value) <= 8192
            for value in (token, refresh)
        ):
            raise AirzoneAuthError("Invalid Airzone authentication response")
        self._token, self._refresh_token = token, refresh
        self._refresh_at = monotonic() + REFRESH_SECONDS

    async def _login(self):
        self._token = self._refresh_token = None
        try:
            self._set_tokens(
                await self._request(
                    "POST",
                    "auth/login",
                    body={
                        "email": self._username,
                        "password": self._password,
                    },
                )
            )
        except AirzoneAuthError:
            self._block(AUTH_BACKOFF, AirzoneAuthError)
            raise

    async def _renew(self):
        if self._refresh_token:
            try:
                self._set_tokens(
                    await self._request(
                        "GET",
                        "auth/refreshToken/" + quote(self._refresh_token, safe=""),
                    )
                )
                return
            except AirzoneAuthError:
                pass
        await self._login()

    async def _get(self, path, params=None):
        async with self._lock:
            if monotonic() < self._blocked_until:
                raise self._blocked_error("Airzone retry delayed")
            if not self._token or monotonic() >= self._refresh_at:
                await self._renew()
            try:
                return await self._request("GET", path, params=params)
            except AirzoneAuthError:
                await self._renew()
                try:
                    return await self._request("GET", path, params=params)
                except AirzoneAuthError:
                    self._block(AUTH_BACKOFF, AirzoneAuthError)
                    raise

    async def installations(self):
        result = await self._get("installations")
        return {
            _identity(row.get("installation_id")): str(
                row.get("name") or row["installation_id"]
            )
            for row in _rows(result, "installations")
        }

    async def devices(self, installation):
        result = await self._get(
            "installations/" + quote(_identity(installation), safe="")
        )
        devices = [
            row for group in _rows(result, "groups") for row in _rows(group, "devices")
        ]
        names = {}
        for row in devices:
            if (
                row.get("type") == "az_zone"
                and (key := _zone_key(row))
                and row.get("name")
            ):
                names.setdefault(key, set()).add(str(row["name"]))
        airq = {}
        for row in devices:
            if row.get("type") == "az_airqsensor":
                identity = _identity(row.get("device_id"))
                linked = ", ".join(sorted(names.get(_zone_key(row), ())))
                airq[identity] = "AirQ " + (
                    linked or str(row.get("name") or identity[-6:])
                )
        return airq

    async def status(self, installation, device):
        return await self._get(
            "devices/" + quote(_identity(device), safe="") + "/status",
            {"installation_id": _identity(installation)},
        )
