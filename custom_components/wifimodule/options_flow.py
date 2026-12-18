"""Configure demand sensors and numeric thresholds using native HA selectors."""

import voluptuous as vol
from aiohttp import CookieJar
from homeassistant.config_entries import OptionsFlowWithReload
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.helpers.selector import (
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .airzone_api import AirzoneApi, AirzoneAuthError, AirzoneError, AirzoneRateLimited
from .automatic import validate_sensors
from .const import DOMAIN
from .demand import KINDS, PARAMETERS, Settings


class WifiModuleOptionsFlow(OptionsFlowWithReload):
    # Only changing the Airzone connection requires an entry reload. Ordinary
    # regulation settings are already applied live and persisted by the engine.
    automatic_reload = False

    async def async_step_init(self, user_input=None):
        choices = ["regulation", "airzone"]
        if self.config_entry.options.get("airzone"):
            choices.append("airzone_disconnect")
        return self.async_show_menu(step_id="init", menu_options=choices)

    async def async_step_airzone(self, user_input=None):
        errors = {}
        if user_input is not None:
            session = async_create_clientsession(
                self.hass, cookie_jar=CookieJar(), auto_cleanup=False
            )
            try:
                api = AirzoneApi(
                    session, user_input["username"], user_input["password"]
                )
                self._airzone_installations = await api.installations()
                if not self._airzone_installations:
                    errors["base"] = "airzone_no_installations"
                else:
                    self._airzone_credentials = dict(user_input)
            except AirzoneAuthError:
                errors["base"] = "airzone_invalid_auth"
            except AirzoneRateLimited:
                errors["base"] = "airzone_rate_limited"
            except AirzoneError:
                errors["base"] = "airzone_cannot_connect"
            finally:
                session.detach()
            if not errors:
                return await self.async_step_airzone_installation()
        return self.async_show_form(
            step_id="airzone",
            data_schema=vol.Schema(
                {
                    vol.Required("username"): TextSelector(
                        TextSelectorConfig(type=TextSelectorType.EMAIL)
                    ),
                    vol.Required("password"): TextSelector(
                        TextSelectorConfig(type=TextSelectorType.PASSWORD)
                    ),
                }
            ),
            errors=errors,
        )

    async def async_step_airzone_installation(self, user_input=None):
        errors = {}
        if user_input is not None:
            installation = user_input["installation_id"]
            if installation not in self._airzone_installations:
                errors["base"] = "airzone_cannot_connect"
            elif any(
                other.entry_id != self.config_entry.entry_id
                and other.options.get("airzone", {}).get("installation_id")
                == installation
                for other in self.hass.config_entries.async_entries(DOMAIN)
            ):
                errors["base"] = "airzone_already_configured"
            else:
                self.automatic_reload = True
                return self.async_create_entry(
                    title="",
                    data={
                        **self.config_entry.options,
                        "airzone": {
                            **self._airzone_credentials,
                            "installation_id": installation,
                        },
                    },
                )
        return self.async_show_form(
            step_id="airzone_installation",
            data_schema=vol.Schema(
                {vol.Required("installation_id"): vol.In(self._airzone_installations)}
            ),
            errors=errors,
        )

    async def async_step_airzone_disconnect(self, user_input=None):
        if user_input is not None:
            options = dict(self.config_entry.options)
            options.pop("airzone", None)
            self.automatic_reload = True
            return self.async_create_entry(title="", data=options)
        return self.async_show_form(
            step_id="airzone_disconnect", data_schema=vol.Schema({})
        )

    async def async_step_regulation(self, user_input=None):
        entry = self.config_entry
        automatic = getattr(getattr(entry, "runtime_data", None), "automatic", None)
        stored = entry.options.get("automatic", {})
        sensors = (
            automatic.sensors
            if automatic
            else {k: stored.get("sensors", {}).get(k, []) for k in KINDS}
        )
        settings = (
            automatic.settings
            if automatic
            else Settings.from_dict(stored.get("settings", {}))
        )
        errors = {}
        if user_input is not None:
            try:
                sensors = validate_sensors(
                    self.hass, {k: user_input.get(k + "_sensors", []) for k in KINDS}
                )
                settings = Settings.from_dict({k: user_input[k] for k in PARAMETERS})
                if stored.get("enabled") and not any(sensors.values()):
                    raise ValueError("Select at least one sensor")
                if automatic:
                    await automatic.configure(
                        sensors=sensors, settings=settings.as_dict()
                    )
            except ValueError, KeyError, TypeError:
                errors["base"] = "invalid_automatic_config"
            else:
                return self.async_create_entry(
                    title="",
                    data=dict(entry.options)
                    if automatic
                    else {
                        **entry.options,
                        "automatic": {
                            **stored,
                            "sensors": sensors,
                            "settings": settings.as_dict(),
                        },
                    },
                )
        schema = {
            vol.Optional(k + "_sensors", default=sensors[k]): EntitySelector(
                EntitySelectorConfig(domain="sensor", multiple=True)
            )
            for k in KINDS
        }
        schema.update(
            {
                vol.Required(k, default=getattr(settings, k)): NumberSelector(
                    NumberSelectorConfig(
                        min=low, max=high, step=step, mode=NumberSelectorMode.BOX
                    )
                )
                for k, (_, low, high, step) in PARAMETERS.items()
            }
        )
        return self.async_show_form(
            step_id="regulation", data_schema=vol.Schema(schema), errors=errors
        )
