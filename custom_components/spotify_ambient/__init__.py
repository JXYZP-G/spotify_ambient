from __future__ import annotations
from dataclasses import dataclass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.config_entry_oauth2_flow import OAuth2Session, async_get_config_entry_implementation
from .api import SpotifyAmbientApi
from .cache import PaletteCache
from .const import DOMAIN
from .coordinator import SpotifyAmbientCoordinator

PLATFORMS = [Platform.SENSOR, Platform.SWITCH]


@dataclass(slots=True)
class SpotifyAmbientRuntimeData:
    coordinator: SpotifyAmbientCoordinator


type SpotifyAmbientConfigEntry = ConfigEntry[SpotifyAmbientRuntimeData]


async def async_setup_entry(hass: HomeAssistant, entry: SpotifyAmbientConfigEntry) -> bool:
    implementation = await async_get_config_entry_implementation(hass, entry)
    api = SpotifyAmbientApi(OAuth2Session(hass, entry, implementation))
    cache = PaletteCache(hass)
    await cache.async_load()
    coordinator = SpotifyAmbientCoordinator(hass, entry, api, cache)
    await coordinator.async_initialize()
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = SpotifyAmbientRuntimeData(coordinator)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SpotifyAmbientConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_options_updated(hass: HomeAssistant, entry: SpotifyAmbientConfigEntry) -> None:
    await entry.runtime_data.coordinator.async_update_options()
