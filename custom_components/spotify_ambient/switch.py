from __future__ import annotations
from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_ON
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.restore_state import RestoreEntity
from .const import DOMAIN


async def async_setup_entry(hass, entry: ConfigEntry, async_add_entities) -> None:
    async_add_entities([SpotifyAmbientModeSwitch(entry.runtime_data.coordinator, entry)])


class SpotifyAmbientModeSwitch(SwitchEntity, RestoreEntity):
    _attr_has_entity_name = True
    _attr_name = "Ambient mode"
    _attr_icon = "mdi:lightbulb-auto"

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        self.coordinator = coordinator
        self._attr_unique_id = f"{entry.entry_id}_ambient_mode"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name="Spotify Ambient",
            manufacturer="Spotify Ambient",
        )

    @property
    def is_on(self) -> bool:
        return self.coordinator.ambient_enabled

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        previous = await self.async_get_last_state()
        await self.coordinator.async_set_ambient_enabled(
            previous is not None and previous.state == STATE_ON
        )
        self.async_write_ha_state()

    async def async_turn_on(self, **kwargs) -> None:
        await self.coordinator.async_set_ambient_enabled(True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        await self.coordinator.async_set_ambient_enabled(False)
        self.async_write_ha_state()
