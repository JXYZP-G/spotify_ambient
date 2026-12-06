# Spotify Ambient

Bring your Spotify listening experience into your home with dynamic Philips Hue lighting. Spotify Ambient extracts a colour palette from the currently playing track's album artwork and applies it to selected Hue lights through Home Assistant.

> **Current release:** `v0.3.2`

## Features

- **Spotify integration:** Connect your Spotify account using Home Assistant's OAuth flow.
- **Artwork-based colours:** Extracts a palette from the current album artwork.
- **Configurable light groups:** Assign lights to primary, secondary, and accent colour groups.
- **Adaptive polling:** Adjusts update frequency based on playback state.
- **Artwork caching:** Avoids repeatedly processing the same artwork.
- **Presence-aware operation:** Ambient lighting only runs while the configured Home Assistant `person.*` entity is `home`.
- **Light-state protection:** Only lights that were already on when a music session starts are eligible for colour changes. Lights that were off are not turned on by the integration.
- **State restoration:** Captures the selected lights' original state and supported brightness/colour attributes, then restores those attributes when Ambient Mode is disabled, presence changes to not-home, or playback stops or pauses.

## Requirements

- Home Assistant (the integration manifest currently declares Home Assistant **2026.7.0** as the minimum HACS version).
- A Spotify account and an application registered in the [Spotify Developer Dashboard](https://developer.spotify.com/dashboard).
- Philips Hue integration configured in Home Assistant.
- Hue lights available to Home Assistant.
- A Home Assistant `person.*` entity for presence detection.

## Installation

### HACS

1. Open **HACS** in Home Assistant.
2. Open **Integrations**.
3. Select the three-dot menu and choose **Custom repositories**.
4. Add `https://github.com/JXYZP-G/spotify_ambient`.
5. Select **Integration** as the category and add the repository.
6. Find **Spotify Ambient**, install it, and restart Home Assistant.

Once the repository is included in the HACS default store, it should be discoverable directly without adding it as a custom repository.

### Manual installation

1. Download the [latest release](https://github.com/JXYZP-G/spotify_ambient/releases/latest).
2. Copy the `custom_components/spotify_ambient` directory into your Home Assistant `/config/custom_components/` directory.
3. Restart Home Assistant.

Your resulting directory should look like this:

```text
/config/
└── custom_components/
    └── spotify_ambient/
        ├── __init__.py
        ├── manifest.json
        └── ...
```

## Spotify application setup

1. Open the [Spotify Developer Dashboard](https://developer.spotify.com/dashboard) and create an application.
2. In the application's settings, add this exact Redirect URI:

   `https://my.home-assistant.io/redirect/oauth`

3. Save the application and copy its **Client ID** and **Client Secret**.
4. In Home Assistant, go to **Settings → Devices & services → Add integration**.
5. Search for **Spotify Ambient** and follow the OAuth/credential prompts.
6. When Home Assistant asks for application credentials, enter the Spotify Client ID and Client Secret.

The redirect URI must match exactly, including the scheme and path.

## Configure Ambient Mode

After adding the integration, open its options and configure:

| Setting | Description |
| --- | --- |
| Primary-color lights | Lights assigned the primary extracted colour |
| Secondary-color lights | Lights assigned the secondary extracted colour |
| Accent-color lights | Lights assigned the accent extracted colour |
| Presence person | The `person.*` entity that must be `home` |
| Ambient brightness | Brightness used while applying the palette |
| Transition time | Duration of colour transitions |

Choose the lights that belong to the room or Hue Entertainment Area you want to use. A light can be assigned to the group that best suits your setup.

## Safety and restoration behaviour

Spotify Ambient is designed to avoid unexpectedly turning lights on or overriding lights that were already off:

- The configured presence entity must be exactly `home`. Missing presence configuration and every other state fail closed.
- Only selected lights that were already **ON** when a music session begins are eligible for ambient colour changes.
- Lights that were **OFF** at session start are not turned on by this integration.
- A light manually switched off during playback is not switched back on by later track updates or restoration.
- The integration captures the initial on/off state and supported brightness/colour attributes before applying the first palette.
- Captured attributes are restored when Ambient Mode is disabled, presence becomes not-home, or Spotify playback stops or pauses.

**Hue scene limitation:** Home Assistant does not expose a reliable active Hue scene identifier to restore the named scene itself. Spotify Ambient restores captured light attributes instead. For the most complete result, select all lights that are part of the room's normal Hue scene.

## Troubleshooting

**Spotify OAuth setup fails**
- Verify that the Redirect URI in the Spotify Developer Dashboard is exactly `https://my.home-assistant.io/redirect/oauth`.
- Confirm that the Client ID and Client Secret belong to the same Spotify application.
- Restart Home Assistant after installing or updating the integration.

**Ambient lighting does not start**
- Confirm Spotify is actively playing.
- Confirm that the configured `person.*` entity state is exactly `home`.
- Check that the selected lights were already on when the music session began.
- Confirm the Philips Hue integration and selected light entities are available.

**A light does not return to its original named Hue scene**
- The integration restores captured light attributes, not the Hue scene identifier. See the limitation above.

For bugs and feature requests, please [open a GitHub issue](https://github.com/JXYZP-G/spotify_ambient/issues).

## Support and contributions

- **Issues:** [GitHub Issues](https://github.com/JXYZP-G/spotify_ambient/issues)
- **Source code:** [GitHub repository](https://github.com/JXYZP-G/spotify_ambient)
- **Releases:** [GitHub Releases](https://github.com/JXYZP-G/spotify_ambient/releases)

## License

This project is distributed under the [MIT License](LICENSE).
