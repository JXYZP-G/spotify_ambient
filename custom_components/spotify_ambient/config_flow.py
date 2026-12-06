from __future__ import annotations
from typing import Any
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.config_entries import ConfigFlowResult
from homeassistant.const import CONF_TOKEN
from homeassistant.helpers import config_entry_oauth2_flow
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import EntitySelector, EntitySelectorConfig, NumberSelector, NumberSelectorConfig, NumberSelectorMode
from .const import (
    CONF_ACCENT_LIGHTS, CONF_BRIGHTNESS, CONF_PRESENCE_ENTITY,
    CONF_PRIMARY_LIGHTS, CONF_SECONDARY_LIGHTS, CONF_TRANSITION,
    DOMAIN, LOGGER, SPOTIFY_API_BASE, SPOTIFY_SCOPES,
)


class SpotifyAmbientConfigFlow(config_entry_oauth2_flow.AbstractOAuth2FlowHandler, domain=DOMAIN):
    VERSION = 1
    DOMAIN = DOMAIN

    @property
    def logger(self):
        return LOGGER

    @property
    def extra_authorize_data(self) -> dict:
        return {"scope": SPOTIFY_SCOPES, "show_dialog": "false"}

    async def async_oauth_create_entry(self, data: dict[str, Any]) -> ConfigFlowResult:
        session = async_get_clientsession(self.hass)
        async with session.get(
            f"{SPOTIFY_API_BASE}/me",
            headers={"Authorization": f"Bearer {data[CONF_TOKEN]['access_token']}"},
        ) as response:
            response.raise_for_status()
            profile = await response.json()
        await self.async_set_unique_id(profile["id"])
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title=profile.get("display_name") or profile["id"], data=data)

    @staticmethod
    def async_get_options_flow(config_entry: config_entries.ConfigEntry):
        return SpotifyAmbientOptionsFlow()


class SpotifyAmbientOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        options = self.config_entry.options
        lights = EntitySelector(EntitySelectorConfig(domain="light", multiple=True))
        person = EntitySelector(EntitySelectorConfig(domain="person"))
        schema = vol.Schema({
            vol.Optional(CONF_PRIMARY_LIGHTS, default=options.get(CONF_PRIMARY_LIGHTS, [])): lights,
            vol.Optional(CONF_SECONDARY_LIGHTS, default=options.get(CONF_SECONDARY_LIGHTS, [])): lights,
            vol.Optional(CONF_ACCENT_LIGHTS, default=options.get(CONF_ACCENT_LIGHTS, [])): lights,
            vol.Required(CONF_PRESENCE_ENTITY): person,
            vol.Required(CONF_BRIGHTNESS, default=options.get(CONF_BRIGHTNESS, 200)): NumberSelector(
                NumberSelectorConfig(min=1, max=255, step=1, mode=NumberSelectorMode.SLIDER)
            ),
            vol.Required(CONF_TRANSITION, default=options.get(CONF_TRANSITION, 1.5)): NumberSelector(
                NumberSelectorConfig(min=0, max=10, step=0.5, mode=NumberSelectorMode.SLIDER)
            ),
        })
        return self.async_show_form(step_id="init", data_schema=schema)
