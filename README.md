# Spotify Ambient

Synchronize Spotify album artwork colors with Home Assistant lights.

## Safety behavior (v0.3.0)

- Ambient Mode has a dedicated Home Assistant switch.
- A configured `person.*` entity must be exactly `home`; all other states fail closed.
- Only selected lights that were already ON when a music session begins are eligible.
- Lights that started OFF are never sent a turn-on command.
- A light manually switched OFF during playback is not switched back on by subsequent tracks or restoration.
- Original on/off state, brightness, and supported color attributes are saved before the first palette is applied.
- When Ambient Mode is disabled, presence becomes not-home, or Spotify stops/pauses, the saved state is restored.

Home Assistant does not expose a reliable active Hue scene identifier. This integration restores captured light attributes, not the named scene itself. Select all lights used by the room scene for the most complete restoration.

## HACS

Add `https://github.com/JXYZP-G/spotify_ambient` in HACS → Integrations → Custom repositories, category Integration. Install and restart Home Assistant.

## Manual

Copy `custom_components/spotify_ambient` into `/config/custom_components/` and restart.

## Configuration

Configure the three palette groups and choose a `person.*` presence entity. No configured person or any state other than `home` means no lighting changes.
