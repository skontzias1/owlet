# Owlet Custom Integration

[![GitHub Release][releases-shield]][releases]
[![GitHub Activity][commits-shield]][commits]

[![License][license-shield]][license]

[![hacs][hacsbadge]][hacs]
[![Project Maintenance][maintenance-shield]][user_profile]

A custom component for the Owlet smart sock.

This is a maintained continuation of [ryanbdclark/owlet](https://github.com/ryanbdclark/owlet), which was archived in 2025. It bundles [pyowletapi](https://github.com/ryanbdclark/pyowletapi) (MIT) under `custom_components/owlet/pyowletapi`. Existing installs of the original integration keep their entities when switched to this repository, because the domain and entity IDs are unchanged.

> **Not a medical device.** This reads Owlet's cloud API, which is unofficial and can change without notice. Keep using the Owlet app and base station for alarms.

## Installation

1. In [HACS](https://hacs.xyz/), open the menu, choose "Custom repositories", and add `https://github.com/itsjustlabs/owlet` as an Integration. Then download "Owlet".
2. Restart Home Assistant.
3. [![Add Integration][add-integration-badge]][add-integration] or in the HA UI go to "Settings" -> "Devices & Services" then click "+" and search for "Owlet Smart Sock".


<!---->

## Usage

The `Owlet` integration offers integration with the Owlet Smart Sock cloud service. This provides sensors such as heart rate, oxygen saturation, charge percentage.

This integration provides the following entities:

- Binary sensors - charging status, awake, sock off, high heart rate alert, low heart rate alert, high oxygen alert, low oxygen alert, critical oxygen alert, low battery alert, critical battery alert, lost power alert, and sock disconnected alert.
- Sensors - battery level, oxygen saturation, oxygen saturation 10 minute average, heart rate, battery time remaining, signal strength, skin temperature, sleep state, last updated, and movement and movement bucket (disabled by default).
- Readings stale - turns on when the sock's live readings are more than 2 minutes old while it is off the charger. The time is a setting (see Options). On a Smart Sock 2, the sock counts as live while either heart rate or oxygen is still updating. Heart rate, oxygen and the other live readings show as unavailable while this is on, instead of repeating the last value. If readings stay stale for over an hour while the base station is on, a warning also appears under Settings → System → Repairs; it clears itself when readings return.
- Switch - base station on/off.
- Monitoring state - one of monitoring, low signal, base station off, readings stale, charging, or charged. Handy for a dashboard tile or a single automation trigger.
- Low signal and discomfort alert binary sensors, plus Owlet's high/medium/low priority alarm flags (disabled by default).
- Firmware update status (diagnostic).
- Base station firmware and sock firmware versions, and a read-only Base station monitoring binary sensor (diagnostic).
- Owlet's raw status codes, disabled by default because their values aren't documented: Dream priority alarm, alert paused status, alerts mask, sock connection status, base battery status and base monitoring status.
- Sleep session - Smart Sock 3 only. Owlet's own sleep sessions aren't in the API this integration uses, so it tracks them itself:
  - **Sleep session** is on while a session is in progress.
  - **Session started** and **Session ended** give the times. Session ended is unknown while the session is still running.
  - **Time asleep**, **Time awake**, **Light sleep time** and **Deep sleep time** are in minutes.
  - **Wakings** counts the times the baby woke for at least 2 minutes after falling asleep.

  A session starts when the sock begins reporting a sleep state. It ends when the sock goes on the charger, or after 30 minutes without live readings. The totals stay until the next session starts, and are kept across restarts. Gaps of more than 5 minutes without readings don't count towards any total. These totals won't exactly match the Owlet app, which works sessions out its own way.

## Dashboard

[`dashboards/owlet.yaml`](dashboards/owlet.yaml) is a ready-made dashboard that only uses cards built into Home Assistant, adapted from [LucasVollebergh/owlet](https://github.com/LucasVollebergh/owlet). It has two views.

**Tonight** is laid out like the Owlet app's home screen:

- A headline such as "Baby is in light sleep" and how long the session has run, or what the sock is doing when it isn't monitoring, such as charging and its battery level. To use your baby's name, change `'Baby'` at the top of the first card.
- Live health readings: pulse rate, oxygen, sleep state and skin temperature, plus any Owlet alert that is on. They show only while the sock is monitoring, so nothing reads "unavailable" between sessions.
- Sleep summary: time asleep, wakings, and awake, light and deep sleep time for the current or last session, with a 12-hour sleep timeline.
- The sock: base station switch, status, battery remaining and signal.

**Details** has everything else:

- **Now:** a monitoring state tile, heart rate and O2 gauges, the 10-minute O2 average, skin temperature, sleep state, sock off, charging and the base station switch. A banner shows when readings are stale.
- **Owlet alerts:** each alert appears only while it's on; otherwise the card says none are on.
- **Last 12 hours:** heart rate, O2, and sleep.
- **Trends:** daily min/mean/max of heart rate, O2 and skin temperature over 30 days.
- **Device:** battery, signal and last reading.

It's made for the Smart Sock 3. A Smart Sock 2 doesn't report skin temperature, sleep state, sleep sessions or the 10-minute O2 average, so those cards say "Entity not available".

To install it:

1. **Find your prefix.** Open Settings → Devices & services → Owlet, open your sock, and click the heart rate entity, then the cog. The prefix is everything between `sensor.` and `_heart_rate`. For example, `sensor.owlet_sock_ab12cd34_heart_rate` has the prefix `owlet_sock_ab12cd34`.
2. **Prepare the YAML.** Copy the file into a text editor and replace every `owlet_sock_serial_number` with your prefix.
3. **Create the dashboard.** Go to Settings → Dashboards → Add dashboard → New dashboard from scratch, then open it.
4. **Paste it.** Choose the pencil, then ⋮ → Raw configuration editor, replace everything with your YAML, and save.

The entity IDs assume Home Assistant is in English. If a card says "Entity not available", check that entity's ID on the device page. With more than one sock, duplicate the view and use the other sock's prefix. The daily trends start filling in from when the integration was installed. Gauge ranges are for display only and have no medical meaning; alerts come from Owlet.

## Blueprints

Ready-made automations that notify a phone with the Home Assistant Companion app. Adapted from [LucasVollebergh/owlet](https://github.com/LucasVollebergh/owlet).

| Blueprint | What it does | Import |
| --- | --- | --- |
| Owlet alert notification | Notifies when any of the Owlet alerts you pick turns on. Optionally sends it as a critical notification, which sounds even on silent or do not disturb. | [![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fitsjustlabs%2Fowlet%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fowlet%2Fowlet_alert_notification.yaml) |
| Owlet readings stale notification | Notifies when a sock's Readings stale sensor turns on, after an optional extra delay, and optionally again when readings come back. | [![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fitsjustlabs%2Fowlet%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fowlet%2Fowlet_stale_data_notification.yaml) |

Like the integration, these depend on polling Owlet's cloud and can be late. Keep the Owlet base station and app as your alarm.

## Development

```bash
uv venv --python 3.13 .venv
uv pip install --python .venv -r requirements_test.txt
.venv/bin/python -m pytest
```

Changes reach `main` only through pull requests. To release, bump `version` in `custom_components/owlet/manifest.json` and add a matching `## <version>` section to `CHANGELOG.md` in the same pull request. When it merges, the Release workflow runs the tests, tags the version, and publishes `owlet.zip` with that changelog section as the notes. Merges that don't change the version publish nothing.

## Reconfigure

To change the region or log in again without removing the integration, open Settings → Devices & services → Owlet → ⋮ → **Reconfigure**.

## Options

- Seconds between polling - Number of seconds between each call for data from the owlet cloud service, default is 5 seconds.
- Minutes before readings count as stale - how long the sock can go without a new reading before live readings show as unavailable and Readings stale turns on. Default 2; 0 turns stale detection off.

---

[commits-shield]: https://img.shields.io/github/commit-activity/w/itsjustlabs/owlet?style=for-the-badge
[commits]: https://github.com/itsjustlabs/owlet/commits/main
[hacs]: https://github.com/hacs/integration
[hacsbadge]: https://img.shields.io/badge/HACS-Custom-orange.svg?style=for-the-badge
[license]: LICENSE
[license-shield]: https://img.shields.io/github/license/itsjustlabs/owlet.svg?style=for-the-badge
[maintenance-shield]: https://img.shields.io/badge/maintainer-itsjustlabs-blue.svg?style=for-the-badge
[releases-shield]: https://img.shields.io/github/release/itsjustlabs/owlet.svg?style=for-the-badge
[releases]: https://github.com/itsjustlabs/owlet/releases
[user_profile]: https://github.com/itsjustlabs
[add-integration]: https://my.home-assistant.io/redirect/config_flow_start?domain=owlet
[add-integration-badge]: https://my.home-assistant.io/badges/config_flow_start.svg
