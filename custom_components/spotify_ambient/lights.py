from __future__ import annotations
from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS, ATTR_COLOR_TEMP_KELVIN, ATTR_EFFECT, ATTR_HS_COLOR,
    ATTR_RGB_COLOR, ATTR_TRANSITION, ATTR_XY_COLOR,
    DOMAIN as LIGHT_DOMAIN, SERVICE_TURN_OFF, SERVICE_TURN_ON,
)
from homeassistant.const import (
    ATTR_ENTITY_ID, STATE_OFF, STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import (
    CONF_ACCENT_LIGHTS, CONF_BRIGHTNESS, CONF_PRIMARY_LIGHTS,
    CONF_SECONDARY_LIGHTS, CONF_TRANSITION, DOMAIN, LIGHT_SNAPSHOT_VERSION,
    LOGGER,
)
from .models import RGBColor

_RESTORABLE_ATTRIBUTES = (
    ATTR_BRIGHTNESS, ATTR_XY_COLOR, ATTR_HS_COLOR, ATTR_RGB_COLOR,
    ATTR_COLOR_TEMP_KELVIN, ATTR_EFFECT,
)


class SpotifyAmbientLightController:
    """Never take over a light that was off at the start of a music session."""

    def __init__(self, hass: HomeAssistant, entry_id: str, options: dict) -> None:
        self.hass = hass
        self.options = options
        self._store: Store[dict[str, Any]] = Store(
            hass, LIGHT_SNAPSHOT_VERSION, f"{DOMAIN}.light_snapshot.{entry_id}"
        )
        self._snapshot: dict[str, Any] | None = None

    async def async_load(self) -> None:
        self._snapshot = await self._store.async_load()

    @property
    def has_snapshot(self) -> bool:
        return bool(self._snapshot)

    def configured_entities(self) -> list[str]:
        result, seen = [], set()
        for key in (CONF_PRIMARY_LIGHTS, CONF_SECONDARY_LIGHTS, CONF_ACCENT_LIGHTS):
            for entity_id in self.options.get(key, []):
                if entity_id not in seen:
                    seen.add(entity_id)
                    result.append(entity_id)
        return result

    async def async_capture_snapshot(self) -> set[str]:
        if self._snapshot is not None:
            return {e for e, v in self._snapshot.items() if v.get("state") == STATE_ON}
        snapshot, initially_on = {}, set()
        for entity_id in self.configured_entities():
            state = self.hass.states.get(entity_id)
            if state is None or state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE):
                continue
            saved = {"state": state.state}
            if state.state == STATE_ON:
                initially_on.add(entity_id)
                attrs = {}
                for key in _RESTORABLE_ATTRIBUTES:
                    value = state.attributes.get(key)
                    if value is not None:
                        attrs[key] = list(value) if isinstance(value, tuple) else value
                saved["attributes"] = attrs
            snapshot[entity_id] = saved
        if snapshot:
            self._snapshot = snapshot
            await self._store.async_save(snapshot)
            LOGGER.info("Saved pre-Ambient state for %d lights; %d were on", len(snapshot), len(initially_on))
        return initially_on

    async def async_apply_palette(self, palette: list[RGBColor], initially_on: set[str]) -> None:
        if not initially_on:
            return
        brightness = int(self.options.get(CONF_BRIGHTNESS, 200))
        transition = float(self.options.get(CONF_TRANSITION, 1.5))
        groups = (
            (self.options.get(CONF_PRIMARY_LIGHTS, []), palette[0]),
            (self.options.get(CONF_SECONDARY_LIGHTS, []), palette[1]),
            (self.options.get(CONF_ACCENT_LIGHTS, []), palette[2]),
        )
        handled = set()
        for entity_ids, color in groups:
            targets = []
            for entity_id in entity_ids:
                if entity_id in handled:
                    continue
                handled.add(entity_id)
                state = self.hass.states.get(entity_id)
                if entity_id in initially_on and state is not None and state.state == STATE_ON:
                    targets.append(entity_id)
            if targets:
                await self.hass.services.async_call(
                    LIGHT_DOMAIN, SERVICE_TURN_ON,
                    {ATTR_ENTITY_ID: targets, ATTR_RGB_COLOR: list(color),
                     ATTR_BRIGHTNESS: brightness, ATTR_TRANSITION: transition},
                    blocking=False,
                )

    async def async_restore_snapshot(self) -> None:
        if not self._snapshot:
            return
        for entity_id, saved in self._snapshot.items():
            current = self.hass.states.get(entity_id)
            if current is None or current.state in (STATE_UNKNOWN, STATE_UNAVAILABLE):
                continue
            # Respect a manual OFF during playback; don't turn it back on.
            if saved.get("state") == STATE_ON:
                if current.state != STATE_ON:
                    continue
                attrs = saved.get("attributes", {})
                data = {ATTR_ENTITY_ID: entity_id}
                if ATTR_BRIGHTNESS in attrs:
                    data[ATTR_BRIGHTNESS] = attrs[ATTR_BRIGHTNESS]
                for key in (ATTR_XY_COLOR, ATTR_HS_COLOR, ATTR_RGB_COLOR, ATTR_COLOR_TEMP_KELVIN):
                    if key in attrs:
                        data[key] = attrs[key]
                        break
                if attrs.get(ATTR_EFFECT) not in (None, "none"):
                    data[ATTR_EFFECT] = attrs[ATTR_EFFECT]
                await self.hass.services.async_call(LIGHT_DOMAIN, SERVICE_TURN_ON, data, blocking=True)
            elif saved.get("state") == STATE_OFF and current.state != STATE_OFF:
                await self.hass.services.async_call(
                    LIGHT_DOMAIN, SERVICE_TURN_OFF, {ATTR_ENTITY_ID: entity_id}, blocking=True
                )
        self._snapshot = None
        await self._store.async_remove()
        LOGGER.info("Restored saved light states")
