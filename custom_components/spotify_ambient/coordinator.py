from __future__ import annotations
from aiohttp import ClientError
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from .api import SpotifyAmbientApi
from .cache import PaletteCache
from .colors import extract_palette
from .const import (
    CONF_PRESENCE_ENTITY, DOMAIN, ENDING_INTERVAL, ENDING_THRESHOLD_SECONDS,
    IDLE_INTERVAL, LOGGER, PAUSED_INTERVAL, PLAYING_INTERVAL,
)
from .lights import SpotifyAmbientLightController
from .models import SpotifyAmbientData, SpotifyTrack


class SpotifyAmbientCoordinator(DataUpdateCoordinator[SpotifyAmbientData]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: SpotifyAmbientApi, cache: PaletteCache) -> None:
        super().__init__(hass, LOGGER, name=DOMAIN, update_interval=IDLE_INTERVAL, config_entry=entry)
        self.entry, self.api, self.cache = entry, api, cache
        self.light_controller = SpotifyAmbientLightController(hass, entry.entry_id, dict(entry.options))
        self._ambient_enabled = False
        self._ambient_mode_initialized = False
        self._session_active = False
        self._initially_on_lights: set[str] = set()
        self._last_track_id = None
        self._last_artwork_url = None
        self._last_palette = None

    async def async_initialize(self) -> None:
        await self.light_controller.async_load()
        self._session_active = self.light_controller.has_snapshot

    @property
    def ambient_enabled(self) -> bool:
        return self._ambient_enabled

    @property
    def ambient_active(self) -> bool:
        return self._session_active

    @property
    def presence_entity(self) -> str | None:
        return self.entry.options.get(CONF_PRESENCE_ENTITY)

    @property
    def presence_state(self) -> str:
        entity_id = self.presence_entity
        state = self.hass.states.get(entity_id) if entity_id else None
        return state.state if state else "missing"

    @property
    def is_home(self) -> bool:
        return self.presence_state == "home"

    async def async_set_ambient_enabled(self, enabled: bool) -> None:
        self._ambient_mode_initialized = True
        if self._ambient_enabled == enabled:
            if not enabled and self.light_controller.has_snapshot:
                await self._async_end_session()
            return
        self._ambient_enabled = enabled
        if not enabled:
            await self._async_end_session()
            self.async_set_updated_data(self.data)
            return
        self._last_track_id = self._last_artwork_url = None
        await self.async_request_refresh()

    async def _async_update_data(self) -> SpotifyAmbientData:
        try:
            track = await self.api.async_get_current_track()
        except ClientError as err:
            raise UpdateFailed(f"Error communicating with Spotify: {err}") from err

        self._set_next_interval(track)
        if not self._ambient_mode_initialized:
            return SpotifyAmbientData(track=track, palette=self._last_palette)

        if not self._ambient_enabled or not self.is_home:
            if self._session_active or self.light_controller.has_snapshot:
                await self._async_end_session()
            return SpotifyAmbientData(track=track, palette=self._last_palette)

        if track is None or not track.is_playing:
            if self._session_active:
                await self._async_end_session()
            self._last_track_id = self._last_artwork_url = None
            return SpotifyAmbientData(track=track, palette=self._last_palette)

        if not self._session_active:
            self._initially_on_lights = await self.light_controller.async_capture_snapshot()
            if not self._initially_on_lights:
                return SpotifyAmbientData(track=track, palette=self._last_palette)
            self._session_active = True

        changed = track.track_id != self._last_track_id or track.artwork_url != self._last_artwork_url
        if track.track_id != self._last_track_id:
            LOGGER.info("Spotify track changed: %s — %s", track.artists, track.name)
            self._last_track_id = track.track_id

        if track.artwork_url and changed:
            palette = await self._async_get_palette(track.artwork_url)
            self._last_palette = palette
            if self._ambient_enabled and self.is_home:
                await self.light_controller.async_apply_palette(palette, self._initially_on_lights)
            self._last_artwork_url = track.artwork_url

        return SpotifyAmbientData(track=track, palette=self._last_palette)

    async def _async_end_session(self) -> None:
        if self._session_active or self.light_controller.has_snapshot:
            await self.light_controller.async_restore_snapshot()
        self._session_active = False
        self._initially_on_lights.clear()
        self._last_track_id = self._last_artwork_url = None

    def _set_next_interval(self, track: SpotifyTrack | None) -> None:
        if track is None:
            self.update_interval = IDLE_INTERVAL
        elif not track.is_playing:
            self.update_interval = PAUSED_INTERVAL
        elif track.remaining_seconds <= ENDING_THRESHOLD_SECONDS:
            self.update_interval = ENDING_INTERVAL
        else:
            self.update_interval = PLAYING_INTERVAL

    async def _async_get_palette(self, artwork_url: str):
        cached = self.cache.get(artwork_url)
        if cached:
            return cached
        session = async_get_clientsession(self.hass)
        try:
            async with session.get(artwork_url) as response:
                response.raise_for_status()
                image_bytes = await response.read()
        except ClientError as err:
            raise UpdateFailed(f"Unable to download Spotify artwork: {err}") from err
        palette = await self.hass.async_add_executor_job(extract_palette, image_bytes, 3)
        await self.cache.async_set(artwork_url, palette)
        return palette

    async def async_update_options(self) -> None:
        if self._session_active or self.light_controller.has_snapshot:
            await self._async_end_session()
        self.light_controller = SpotifyAmbientLightController(
            self.hass, self.entry.entry_id, dict(self.entry.options)
        )
        await self.light_controller.async_load()
        await self.async_request_refresh()
