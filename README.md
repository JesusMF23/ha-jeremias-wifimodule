# Jeremias / WifiModule for Home Assistant

[![Validate](https://github.com/JesusMF23/ha-jeremias-wifimodule/actions/workflows/validate.yaml/badge.svg)](https://github.com/JesusMF23/ha-jeremias-wifimodule/actions/workflows/validate.yaml)

Community integration for heat-recovery ventilation controlled through **wifimodule.eu**. Includes native Home Assistant entities and a **Jeremias** sidebar panel for modes, profiles and weekly programming. No extra hardware is required. This integration depends on the WifiModule cloud and is not a local Modbus integration.

**1.0.0 is the first community release.** Native controls, sensor regulation and programming share the existing integration. Live acceptance on one installation is documented in [Validation](docs/VALIDATION.md); the owner has authorized release. Optional machine-cloud history is not confirmed for every account/equipment and reports unavailability separately from ventilation control. This is not an official Jeremias product. Inclusion in the HACS default catalogue requires a separate maintainer-reviewed submission.

[Español](README.es.md) · [Protocol and coverage](docs/PROTOCOL.md) · [Validation](docs/VALIDATION.md) · [1.0.0 acceptance](docs/RELEASE_1_0_CHECKLIST.md)

## Vibe coding disclaimer

This project was developed predominantly through **vibe coding**, using AI agents to generate and iterate on much of the implementation. Human direction, automated tests and the live checks documented in [Validation](docs/VALIDATION.md) support development, but do not establish complete hardware coverage or guarantee correctness. It is a community project, not an official Jeremias integration. Review changes and use it with this development approach in mind.

## Features

| Area | Available functionality |
| --- | --- |
| Setup | UI sign-in; building discovery; multiple installations; multiple units per installation; reauthentication and reconfiguration |
| Native controls | Fan with seven levels and off; automatic or manual mode; return to schedule; bypass; timed override; five-minute boost; active profile selector |
| Telemetry | Per-unit power, actual speed, boost, bypass, errors, filter counter, last communication and AQS values when valid |
| Weekly programming | Load a profile; edit daily fixed speeds or saved modes with bypass; copy to multiple days and preview the week; activate profiles; reject stale edits |
| Profiles | Create, rename and delete inactive profiles |
| Modes | Create/edit speed, automatic/manual operation, bypass, colour and name; delete unused modes |
| History | Interactive HA Recorder air-quality graphs; optional manufacturer-cloud chart/table when provided by the equipment/account, with date ranges up to 366 days |
| Other | English/Spanish UI; local JSON export of the loaded programming; redacted diagnostics |

Controls act on **every unit in the selected building**, as the website API does. Sensor entities report each unit separately. The native unit automatic mode is separate from the new Home Assistant sensor regulation.

## Sensor demand control

The existing panel now includes independent Home Assistant Automatic/Manual regulation, real-entity selectors, configurable targets/limits/timing and visible worst-zone diagnostics. First use is Manual with no sensors selected. CO₂ must be ppm; TVOC must be ppb; humidity and higher-is-worse AQI are optional. Raw gases cannot be inferred from AQI. Existing entity IDs and widget operations remain unchanged; direct manual controls pause demand regulation before sending their command.

Settings and mode persist across restarts. Automatic commands use renewable 15-minute overrides; loss of healthy data stops renewals. Ambiguous writes disable automatic control until explicit reactivation. See [detailed behavior](docs/AUTOMATIC_CONTROL.md). HACS installation, changing AirQ gas readings, saved settings and a real HA restart have been verified on one installation. Cloud telemetry has confirmed Automatic speed changes and timed return to Automatic. Independent physical actuation, failure recovery and sustained operation remain acceptance items. Update the existing custom repository through HACS; no second integration is required.

The dashboard shows selected sensors grouped by their registered devices, plus real
Home Assistant history for 6 hours, 24 hours or 7 days. Sliders include exact numeric
inputs; sensor selection uses checkboxes. Choose minimum speed **0** to allow
automatic switch-off; upgrades preserve the existing minimum **1**.

Control already uses the account credentials configured for **wifimodule.eu**.
No ventilation unit LAN IP is configured, so a DHCP address change does not change
the control endpoint. Internet/cloud access is still required; an independent
local/offline fallback is not implemented.

## Optional Airzone Cloud readings

Jeremias can independently connect to your Airzone Cloud account to read AirQ CO₂ (ppm), TVOC (ppb), and humidity (%). It is disabled until you configure it. Sensor regulation works with compatible entities from any Home Assistant integration, including installations that have no Airzone account.

1. Go to Settings → Devices & services → Jeremias / WifiModule → Configure.
2. Select **Connect or change Airzone Cloud**, enter your Airzone email and password, and choose the Airzone installation containing your AirQ sensors.
3. After the entry reloads, wait for the AirQ entities to appear. Select the desired sensors under **Sensors and thresholds** or in the Jeremias panel.
4. To change the account or installation, repeat the connection flow. Use **Disconnect Airzone Cloud** to remove its saved credentials. AirQ measurements then become unavailable.

Jeremias owns its own authenticated HTTP client and session, with no access to the official Airzone Cloud integration's credentials or client. Both integrations may be installed simultaneously. The additional traffic to `https://m.airzonecloud.com` is one status request per discovered AirQ per polling cycle (at least 60 seconds between cycles), installation inventory every 15 minutes, plus authentication and token renewal as needed. Requests are serialized and spaced by at least two seconds per connection. HTTP 429 pauses requests for at least five minutes or the returned numeric Retry-After period. Rejected authentication pauses retries for 15 minutes. Credentials stay in the Home Assistant configuration. The optional connection only reads data and failures affect AirQ availability independently of the ventilation cloud. If you have multiple Jeremias entries, connect a given Airzone installation once and select its HA sensors from the other entries.

**Upgrading from 1.0.x:** configure Airzone explicitly after updating. Jeremias recognizes previously registered AirQ devices by physical device ID in its own registry and reuses their independent entity identifiers whenever the match is unique, preserving names, history and saved sensor selections. Review sensor availability before relying on Automatic. If a device cannot be matched uniquely, select the newly available entities. Existing general sensors, manual controls and vendor schedules continue to work.

## Requirements

- Home Assistant **2026.9.0 or newer**. Tested locally with 2026.9.3.
- An existing WifiModule cloud account with access to the building and paired unit.
- Internet access from Home Assistant to `https://wifimodule.eu`.
- HACS is optional. A built-in WifiModule module is sufficient; no additional gateway is used.

## Install

### HACS custom repository

Repository: `https://github.com/JesusMF23/ha-jeremias-wifimodule`.

1. Open HACS → menu → **Custom repositories**.
2. Enter that repository URL and select **Integration**.
3. Download **Jeremias / WifiModule**, selecting the latest normal release. Beta releases are not required from 0.6.0 onward.
4. Restart Home Assistant.
5. Go to Settings → Devices & services → Add integration → **Jeremias / WifiModule**.
6. Enter your WifiModule email/password in the Home Assistant form and select your building. Add the integration again for another building.

The [default catalogue submission](https://github.com/hacs/default/pull/12282) is pending review. In Home Assistant 2026.11 and later, use Settings → Marketplace and add the repository as a custom repository.

### Manual installation

Copy the entire `custom_components/wifimodule` directory into `/config/custom_components/wifimodule`. Do not nest another `wifimodule` directory inside it. Restart Home Assistant. For a new installation, follow steps 5–6 above. When upgrading, back up the existing folder and preserve the integration entry and credentials. No YAML, copied browser cookie or API key is needed.

The versioned `jeremias-wifimodule-<version>-install.zip` distribution contains the `custom_components` directory and license. Extract it into the Home Assistant configuration directory, preserving that structure.

## Use

Native entities appear under the integration's building and unit devices. Open **Jeremias** in the sidebar as an administrator for the full editor. If a previously cached frontend remains visible after an update, refresh the browser.

1. Wait for the unit's `last_comm` to advance after loading/restarting the integration. Until then physical controls are unavailable; this prevents treating a cached cloud response as current. A lack of progress for ten minutes blocks controls again.
2. **Manual** captures the current reported speed and holds it without expiry. Applying speed 0–7 saves that speed and restores it after restart, once fresh communication is available. Speed 0 means off. Legacy paused Manual with no saved speed migrates to 0. **Jeremias schedule** explicitly releases the hold. Timers remain available for boost and the device’s own automatic mode; their expiry can return control to the schedule.
3. Boost's button uses five minutes. Panel boost requires 1–60 minutes. Choose **Return to schedule** to cancel an override.
4. In **Profiles**, create or select a profile. Open **Weekly schedule** to see all seven days, then select a day and add blocks with a fixed speed (off or 1–7) and a bypass setting. You can also choose a saved mode, for example to use the device's automatic mode. Editing a saved mode affects each schedule that uses it.
5. Review the timeline and select **Save day**. The first block starts at 00:00, times must be distinct, and each profile allows up to 150 blocks per week.
6. Select one or more destination days, then use **Copy & save** to replace their schedules with the rows currently in the editor. If a copy stops partway through, the panel lists the confirmed days. Export covers the loaded profile's week and the profile/mode lists, not every profile's week; there is no import/restore feature yet.
7. Activate the desired profile. A manual override may still take priority: use **Return to schedule** to hand control back to programming.

In **Controls**, select a point on an air quality chart or use **Explore readings** to see its date, time and values by zone. Gaps indicate unavailable readings.

History date fields and overrides use the building's timezone from WifiModule. Because the API accepts timestamps without offsets, a timed command whose expiry falls in a repeated daylight-saving hour is rejected. The server accepts only minute precision, so a timer can be shorter by up to 59 seconds.

Use standard Home Assistant fan, select, switch, button and number actions in automations. Entity names depend on your building and HA language; choose the entities from the automation editor rather than copying guessed IDs. Native fan percentages map to seven levels (e.g. 43% requests level 4). Changing the duration number affects future commands, not an already running timer.

## Boundaries

- Installer calibration, fan balancing, installation type, factory resets, device pairing, ownership transfers, password and account management remain on the vendor website. Exposing those service-role endpoints generically would require model-specific documentation and separate testing.
- Airzone O1/O2 and heating/cooling configuration are not modified. AirQ-to-Jeremias automation requires confirmed sensor entities and user-selected thresholds; it is not enabled automatically.
- Cloud API availability, rate limits, history retention and firmware differences are outside this project's control. API changes may require an integration update.
- Schedule conflict detection compares the loaded week with a fresh read before writing. The server has no observed atomic version check, so simultaneous edits within that small read/write window remain possible. Avoid editing the same profile in two clients at once.
- An acknowledgement is not proof of physical actuation. Unit entities retain reported telemetry until the equipment communicates again. Ambiguous write failures are not automatically retried: reload and inspect the website before repeating a programming operation.
- If units are added/removed from a building, controls and programming writes stop. Use the integration's **Reconfigure** flow to review and accept current membership.

## Privacy and contributing

Credentials are stored in Home Assistant's config entry, used only by the backend and never sent to the custom frontend. Treat your HA configuration and backups as secret. Diagnostics deliberately exclude credentials, account data, identifiers, names and raw telemetry. Programming exports contain your own names and schedule; review before sharing.

Report a failure with HA/integration versions, a redacted diagnostic file and steps to reproduce. Do not attach cookies, passwords, HAR files or full config entries. Source and tests contain fictional fixtures only.

Development: install `requirements-dev.txt` under Python 3.14, run `pytest -q`, `ruff check .`, and `ruff format --check .`. See [validation](docs/VALIDATION.md) for the remaining release acceptance work.

MIT licensed. Brand names identify compatible products; no affiliation or endorsement is claimed.

Use **Edit name** on a sensor card to save its device name in Home Assistant. Cards, charts and diagnostics use the name while entity IDs and history remain unchanged. **Cancel** discards the edit.

## Flexible controls (0.5.0b1)

The sensor picker supports HA integrations independently of brand, search and room/area filtering, unclassified-sensor notices and incompatible-unit explanations. CO₂ ppm, VOC ppb/ppm (normalized to ppb), humidity %, and known-scale AQI are supported. Mass VOC is not converted without composition. Up to 32 entities per variable drive common building-wide demand, not individual outlets.

Manual can remain indefinite or return to sensor Automatic/vendor Schedule after 1–10080 minutes, entered in minutes or hours. Absolute deadlines survive restart. Automatic return requires HA; vendor Schedule also receives the original cloud expiry (minute precision). Boost remains limited to 60 minutes. Select Manual or apply No time limit to cancel a return.

The independent bypass toggle and native switch preserve Automatic and existing Manual timers. Saved request and reported state remain distinct. No outdoor-temperature cooling algorithm is introduced.


## Controls, filter life and releases (0.6.0)

The initial panel groups mode, Manual speed, duration/return and the independent bypass control. Manual controls appear immediately when Manual is selected, before sensor cards and charts. Equipment/maintenance follows the charts. Filter life uses the manufacturer’s remaining-hour register divided by 24 and rounded down, as its website does. A new days-remaining entity preserves the existing hours entity and history. This is a countdown from the equipment, not a prediction from operating hours.

Releases now use plain `X.Y.Z` tags and normal GitHub releases; the manifest, frontend asset version and tag must match. HACS installs releases; the development branch is hidden from its download selector. If an installation used a beta or tracked `main`, download the current normal release through HACS, restart HA and refresh HACS information. Check the installed and available versions on the update entity; do not disable that entity to conceal a mismatch.

See [release and maintenance instructions](docs/RELEASING.md). The [default HACS catalogue submission](https://github.com/hacs/default/pull/12282) is awaiting maintainer review.

[HACS default catalogue submission (pending review)](https://github.com/hacs/default/pull/12282).
