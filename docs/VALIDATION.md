# Validation

## 1.1.1 passive setup and Manual restoration

The [catalog review](https://github.com/hacs/default/pull/12282) identified that the former paused-state migration claimed Manual at speed 0 even for an empty config entry. Regression tests reproduced a `unit-config` write after the first advancing heartbeat on a newly set up Home Assistant entry, with equipment reporting speed 4. They also reproduced the failure for legacy paused options.

The corrected setup is passive unless a valid saved active Manual hold or previously enabled sensor Automatic exists. Tests exercise missing/invalid speeds, inactive saved holds, legacy options, settings-only edits, explicit Manual selection, invalid telemetry, and exact saved-speed restoration after fresh communication, including saved Off. The real setup/controller tests use simulated vendor responses and assert zero cloud writes on passive entries. No physical equipment commands are used for this regression.

## 1.1.0 release readiness

The owner reports that the 1.1.0b1 beta is working after configuring the independent Airzone connection and requested publication and catalog re-review. This is owner-reported acceptance on one installation. Automated tests use fictional device data.

- [Beta validation on f58614c](https://github.com/JesusMF23/ha-jeremias-wifimodule/actions/runs/50244919903): 168 Python tests, 32 frontend tests, formatting and lint checks, minimum/latest Home Assistant, HACS and hassfest all passed. Home Assistant 2026.12.2 was also tested locally.
- Tested separate authenticated sessions, token refresh, rate limiting, late discovery, invalid readings, isolation from WifiModule, unload and preservation of legacy entity identifiers and user-defined names. The official Airzone integration is no longer a dependency.
- Tested the initial login with a stalled localhost HTTP server. The flow returned a connection error, retained no credentials and kept the event loop responsive. The initial household connectivity incident was accompanied by host Wi-Fi disconnections and failures across several integrations. There was no observed out-of-memory event in the logs inspected. The owner subsequently confirmed the beta works.
- Existing scheduling and interactive-chart regressions remain in the suite, including saved Off modes and copying multiple days.
- Stable 1.1.0 is published by the normal release workflow after validation of the tagged commit. The owner has requested the catalog review described in [HACS #12282](https://github.com/hacs/default/pull/12282).

The earlier release sections below preserve historical evidence, including the former AirQ acquisition method. They refer to their respective releases.

## 1.0.1 async timezone regression

HACS review [#12282](https://github.com/hacs/default/pull/12282) identified blocking `ZoneInfo` construction during entry setup and controller initialization. Setup now awaits Home Assistant's timezone resolver for both saved and API-discovered names and passes the resolved object into the controller. The configuration, reauthentication and reconfiguration flows use the same async helper. Persisted data remains a timezone name; no entry migration is required.

Seven new regression cases cover saved/discovered timezone resolution, invalid names failing setup before controller registration, no writes on failed setup, async discovery and a real controller command whose UTC expiry becomes 03:30 in Europe/Madrid across the spring DST jump. Before the fix, six cases failed and one passed; after the fix all seven pass. Full local validation: 153 Python tests, 28 frontend tests, Ruff lint/format and frontend formatting. These tests use a disposable HA instance and simulated vendor responses; no commands were sent to the household equipment for this patch.

## 1.0.0 release authorization and optional history

The owner reports the remaining checks are in order and explicitly authorizes publication of 1.0.0 and submission to the HACS default catalogue. They do not see a machine-history section in the vendor site. Individual physical measurements are not independently claimed by the automated agent.

Machine-cloud history remains an optional, account/equipment-dependent capability; its raw live response/root cause has not been verified here. The UI now explains its scope and shows a query-specific unavailable state without reporting a failed ventilation command. A regression verifies failure and subsequent successful retry preserve sensor Automatic and its timer. Existing backend operations and HA Recorder air-quality charts remain intact. Local suite: 146 Python and 28 frontend tests. Release/deployment/submission results follow after execution.

Release workflow 39385340352 passed minimum/latest HA, HACS and hassfest on immutable tag 1.0.0 / c28c6f9 before publishing. GitHub confirms draft=false/prerelease=false; the downloaded install ZIP matches its SHA256. Official HACS submission [#12282](https://github.com/hacs/default/pull/12282) adds one sorted integration entry from a personal fork, with maintainer edits enabled and the completed template linking successful validations. All 13 upstream checks pass. The PR remains open/unmerged for maintainer review; this is not a claim of catalogue inclusion.

Installed exact 1.0.0 through the existing HACS repository, passed HA configuration validation and restarted after the prompt reported no running scripts/automations. The live footer reports 1.0.0. After fresh communication, ownership remains Schedule and equipment/bypass report Off. The optional cloud-history query now produces its own unavailable status, with no failed-control alert and no change to equipment ownership. Existing Recorder graphs and sensor configuration are preserved.

The earlier pre-1.0.0 notes below are historical evidence and limitations, not a claim that machine-cloud history has since been confirmed on the household account.

## Current result — 0.6.2 / 20 October 2026

146 Python and 26 frontend tests pass locally and on minimum/latest HA CI. HACS and hassfest pass. Normal release 0.6.2 is installed in the existing HA instance, with configuration validation and three real restarts across 0.6.1/0.6.2. Schedule bypass presentation and Manual takeover are corrected. A four-minute Manual-off → Schedule trial survived the second restart and completed without another command. Real inactive-profile day editing/copy/readback was restored. HACS keeps the repository under Downloaded with no pending update; the panel reports installed 0.6.2 and final equipment ownership is Schedule, reported Off/bypass off.

Independent physical bypass/airflow checks, two-zone recovery after the external Airzone Wi-Fi outage, failure recovery at the equipment and 48-hour observation remain on the [1.0.0 checklist](RELEASE_1_0_CHECKLIST.md). Profiles now opens and its real editor/save path works; the machine-cloud History request still fails and is an explicit pre-1.0.0 issue. Full profile/mode CRUD is exercised over disposable localhost HTTP, not destructive writes on the household account. The sections below are historical evidence, followed by the detailed 0.6.1 results.

## Historical installation — 0.3.0b2

5 October 2026. **Published, installed via the existing HACS repository, configured and checked after a real Home Assistant restart. Automatic physical actuation remains pending.**

## Automated evidence

98 tests pass with Python 3.14 and Home Assistant 2026.9.3. The suite includes the 38 original regressions, 50 demand/lifecycle/transport regressions, 9 AirQ bridge checks and one frontend module cache regression. Five dependency deprecation warnings remain; no test failures. Ruff lint/format, Python compilation, all frontend module syntax, Prettier and EN/ES key parity passed.

Real HA ConfigEntry/Coordinator/entity/options classes and local aiohttp transport are used; cloud equipment is mocked. Coverage includes worst-zone demand, asymmetric filtering and delays, hysteresis and bounds, stale/invalid/partial inputs, persistent Manual/error behavior, restart warmup, external-control detection, acknowledgement timeout, renewable override maintenance and cancellation races before transport writes. AirQ coverage includes fresh GETs instead of cached diagnostic snapshots, invalid/disconnected metrics, source reload during a multi-device batch, late discovery and shared poller cancellation on final unload.

Independent review found and verified corrections for transport/control races and an Airzone mid-batch reload. No findings remained in that review scope.

Remote validation on deployed commit `2759bbca399901baddc854476545abbf146d307a`: tests, hassfest and HACS passed. See [the corrective PR checks](https://github.com/JesusMF23/ha-jeremias-wifimodule/pull/2/checks). The preceding feature PR is [#1](https://github.com/JesusMF23/ha-jeremias-wifimodule/pull/1).

## Live installation evidence

- Used the owner's existing authenticated Home Assistant UI and HACS repository. No SSH, new login, additional integration or permission changes.
- Installed 0.3.0b1, then 0.3.0b2 after finding a real frontend cache issue. A version query on panel.js did not invalidate relative imports: old translations broke the new card. Versioning the entire static module directory fixed the issue; a regression verifies distinct nested module URLs across releases.
- Target Home Assistant configuration check succeeded, followed by restart. The corrected panel displayed both original controls and the new regulation settings. No new WifiModule frontend errors were observed after the correction.
- Both physical AirQs exposed CO₂, TVOC and humidity. Values changed between polls and after restart, confirming the adapter reads current status rather than replaying the supplied diagnostic capture.
- Selected both actual gas entity pairs, saved thresholds and bounds, then restarted HA again. Selections, thresholds and Manual mode were retained. Physical recuperator telemetry continued advancing and original controls remained available.
- The recuperator was already under a manual-off override. It remained off; this verification emitted no automatic speed command. No household entity identifiers, raw diagnostic payloads or account information are published in this repository.

The earlier isolated panel harness also verified save/enable/Manual flows, invalid input preservation and retention of an unsaved weekly schedule. Its responses were simulated; those checks do not establish physical actuation.

## Remaining physical acceptance

When the owner chooses to end the manual-off override, enable Automatic and verify actual speed acknowledgement, fast rise/slow fall, active manual takeover, sensor/network loss, HA restart while Automatic and the manufacturer's return to schedule after a 15-minute override expires. These behaviors have automated coverage, but have not all been exercised on this equipment. Mobile and screen-reader acceptance remain untested.

The installation and configuration are complete. Continuous automatic operation and its physical acceptance are deliberately not claimed while the existing manual-off command is being preserved.

## 0.4.0b1 dashboard / zero minimum

- Python suite: 102 passing, including zero demand slow switch-off, rise from zero,
  missing-input protection, zero acknowledgement/renewal/manual takeover and
  persistence. Catalogue tests cover registered names, incompatible units,
  stale and restored readings.
- Frontend tests: 8 passing for steps/gaps/zero, escaped names, checkbox
  selection, zero input, translation parity and long retained histories. Lifecycle
  regressions cover null manual setpoints and late-history responses on reconnect.
- Isolated browser: checkbox save and min=0 payload checked; moving the manual
  slider sends no command, Apply submits speed=0 through the unchanged operation.
  At 390 px, content width equals viewport with no horizontal overflow. Range and
  exact numeric values match, including TVOC full-demand 1000.
- Live deployment and physical actuation evidence are recorded separately. These
  simulated checks are not physical acceptance of automatic on/off or cloud loss.

### Live 0.4.0b1 update

Installed release 0.4.0b1 through the existing HACS repository. The target HA
configuration check passed, and HA restarted successfully with no scripts or
automations running at the restart prompt. The new panel loaded in the user's dark
theme, grouped both real AirQ devices correctly, displayed changing measurements,
and loaded actual Recorder charts plus min/max/last values. The 6-hour period
selector worked. Saved Manual mode, four gas entities, thresholds and minimum 1 /
maximum 7 remained intact; the minimum control now exposes lower bound 0.
No live fan/control/automatic-enable command was issued during this update.


## 0.4.0b2 state versus command

Observed a schedule-controlled building with manual_active=false, retained
manual_speed=0 and fresh reported pwr=1/spe=4. The old UI presented the inactive
manual selection as Off; the reported speed itself follows the equipment
registers. Regression tests reproduce the expired-off selection, preserve active
commands distinct from reported state, hide stale speed summaries, and show Off
for pwr=0 even when spe retains a previous level. 105 Python and 11 frontend
tests pass. No live equipment command was used to manufacture a matching state.
The user's physical-off observation is not disproved by cloud telemetry; an
independent local indication is still needed if the device and cloud disagree.

### Live 0.4.0b2 update

Installed the exact 0.4.0b2 prerelease through HACS. The HA configuration check
passed and the restart confirmation reported no active scripts or automations.
After restarting and reloading the browser, the new labels appeared and Manual
regulation was preserved. During initial heartbeat warmup, the reported speed was
hidden; after communication advanced, it showed 4. Refreshing the panel selected
4 in the clearly labelled command slider instead of the inactive Off value.
Equipment control remained Schedule, with reported power on and speed 4. AirQ
measurements and Recorder graphs loaded. No live equipment command was issued.
The physical-off/cloud-on discrepancy remains unverified pending an independent
observation from the equipment or its local control.

## 0.4.0b3 editable sensor names

105 Python and 15 frontend tests pass. Coverage checks registered versus standalone
sensor cards, escaped names, exact device-registry-only writes, input validation
and error propagation. Isolated browser checks verify Cancel without a write,
blank-name rejection, failure retaining the draft, persistence through the 10-second
reading refresh, Save refreshing both card and graph names, and a 390 px editor.
Live installation evidence is recorded separately; simulation does not establish
physical equipment behavior.

### Live 0.4.0b3 update

Installed the exact prerelease through the existing HACS repository after all
GitHub tests, hassfest and HACS checks passed. HA configuration validation passed
and HA restarted. Both existing AirQ labels and Automatic mode were preserved.
The live panel exposed both Edit name buttons; saving the existing name with
surrounding whitespace succeeded, trimmed the name and retained the card/chart
labels. This was a native device-registry write, not a ventilation command.


## 0.4.0b4 — persistent Manual

Local regression coverage includes saving/restoring off, indefinite manual payloads, fresh-heartbeat gating, acknowledgement and timeout, external takeover, explicit schedule release, queued-write cancellation, and uncertain-write suppression across restart. Responsive preview at 390 × 844 verified Manual/Automatic/Schedule selection, speed 0 applying duration 0, and explicit schedule release. This preview uses fixtures and does not prove physical actuation. Live installation/restart acceptance is recorded separately after deployment.

Local final checks: 118 Python tests and 16 frontend tests passed; Ruff lint/format, Prettier, JS syntax and diff whitespace checks passed.

Live acceptance, 2026-10-05: selected exact 0.4.0b4 in HACS, completed download, passed HA configuration validation and restarted. The panel reported Manual without expiry, target off, actual reported off, equipment control Manual and error 0 after fresh communication. Before upgrading, the prior off override had a visible expiry at 14:54; this update took permanent ownership. This confirms cloud-reported state, not independent physical measurement.

A second real HA restart restored Manual/off without touching controls. Fresh equipment communication again reported off, target off, Manual ownership and error 0. AirQ readings continued updating with the saved device names. Physical Automatic actuation and vendor automatic-lease expiry remain outside this acceptance test.

## 0.5.0b1 validation

Regression coverage adds absolute deadline persistence, both return destinations, bypass retention without cancelling Automatic or timers, ambiguous-write suppression, invalid timer rejection, generic unclassified sensor discovery, incompatible mass VOC, ppm/ppb normalization and hour-to-minute UI conversion. Isolated browser verified a 2-hour Automatic return payload and filtering the picker by bedroom. Live acceptance is recorded after installation. No brand-specific sensor hardware acceptance is inferred from fixtures.

Final local verification: 130 Python and 19 frontend tests; Ruff, Prettier, JS syntax and whitespace checks.


### Live acceptance — 2026-10-07

Installed exact 0.5.0b1 through HACS after all six GitHub checks passed. HA configuration validation passed and HA restarted successfully, preserving Manual speed 4 and bypass on. Applied a one-minute Manual override returning to HA Automatic; the panel subsequently selected Automatic, with target/reported speed 7 driven by living-room TVOC. Toggled the independent bypass off and on: both changes were confirmed by cloud telemetry while Automatic remained selected. Restored indefinite Manual speed 4 and bypass on; fresh telemetry reported 4 and bypass activated. Existing AirQ selections, names and Recorder graphs remained available.

These are live UI and cloud telemetry observations, not independent physical airflow/bypass measurements. Timed return to the vendor schedule and preserving its exact deadline across restart are covered by automated controller tests, not a live timed-schedule/restart trial. No third-party sensor hardware was added during acceptance.

## 0.6.0 initial validation — 2026-10-20

Tests cover integrated Manual placement/visibility, retaining speed and two-hour return drafts across independent bypass changes, native filter-day boundary/invalid inputs, and executing the real release builder with matching, mismatched and prerelease tags. Local UI preview exercises Automatic → Manual, speed 3, two-hour sensor-Automatic return, bypass change with the draft retained, and the resulting control payload (duration 120 minutes). Filter fixture 3227 hours displays 134 days remaining. Preview uses fictional data and does not command real equipment.

Current live HA inspection is blocked: Brave tab acquisition repeatedly times out before page access. The existing installation’s update-entity values and the post-update notification are therefore not yet confirmed. Upstream HACS code exposes a beta-disabled/no-normal-release fallback from installed tag to latest commit; publishing normal releases removes that ambiguity but is not evidence of this installation’s exact persisted state.

Local verification: 140 Python and 23 frontend tests pass; Ruff lint/format, Prettier, YAML parsing and whitespace checks pass. Desktop 1440×1000 and mobile 390×844 previews show Manual controls before the graphs; the mobile document and main both have client/scroll widths of 390, with no horizontal overflow. Browser console has no warnings/errors. Timer + bypass draft retention and the 120-minute command were verified through visible UI. GitHub’s first PR validation passed minimum 2026.9.3 and latest 2026.10.2; the final matrix tests the declared minimum 2026.9.0.

Live connection recovered by opening a fresh Brave tab. HACS repository details confirm downloaded **0.5.0b1** while the re-download dialog proposes **d06be4a** (a documentation-only commit). The actual notification matches the reproduced commit-fallback case. Baseline device mode is Schedule, reported speed 2, bypass off, filter counter 3052 hours. These baseline reads do not change ventilation. All eight PR checks passed (push/PR × minimum 2026.9.0, latest 2026.10.2, hassfest, HACS). The install ZIP retains the previous custom_components layout and LICENSE.

### Live normal-release acceptance

Release workflow run 39377391201 succeeded on immutable tag 0.6.0 / commit b427f6e. All four validation jobs passed before publish. GitHub API confirms draft=false, prerelease=false and latest tag=0.6.0; downloaded install archive passes its published SHA256. HACS refresh then offered 0.6.0 instead of d06be4a. Downloaded through HACS, passed HA configuration validation and restarted once after HA reported no active scripts/automations.

After restart HACS groups Jeremias under **Downloaded**, with **0.6.0** as downloaded version and no pending-update group for this repository. Its README renders the vibe coding disclaimer. The live panel footer reports 0.6.0, preserves Schedule ownership and reports filter life **127 days** from the actual counter of 3052 remaining hours. Existing AirQ device names/selections and Recorder charts remain. No ventilation mode, speed or bypass command was issued during this update. Manual placement, return-duration payload and bypass draft retention were exercised in the isolated browser preview.

## 0.6.1 preparation — 20 October 2026

The Schedule bypass discrepancy was reproduced with failing backend/frontend tests: a saved Automatic preference was displayed as a pending command even though Schedule owned the equipment and reported bypass off. A second failing test reproduced replay of that stale preference when selecting Manual. Snapshots now scope intent to HA-owned modes, Manual captures current reported bypass, and pending confirmation is bounded to 180 seconds after a submitted command. Initial rendering and periodic refresh share the same presentation.

146 Python and 25 frontend tests pass locally. Added acceptance tests exercise full profile/mode CRUD, profile activation, day editing/copy/readback, stale-revision rejection and deletion guards through the real HTTP client against a disposable localhost service. Real HA registry migration verifies that the original fan entity ID and options survive version-1 migration, including a second idempotent migration. These fixtures do not establish manufacturer-cloud write acceptance. Ruff lint/format, Prettier, install ZIP generation and diff whitespace validation pass. Five pre-existing dependency deprecation warnings remain.

Known external incident: the owner confirms that the living-room AirQ's Airzone webserver lost Wi-Fi. Its missing readings are not treated as zero demand or a newly introduced integration defect. Restoration of Wi-Fi and two-zone physical acceptance remain on the [1.0.0 checklist](RELEASE_1_0_CHECKLIST.md). Live 0.6.1 deployment and restart/timer results will be recorded after execution.

### Release and programming checks

PR #13 passed all eight push/PR checks, including minimum HA 2026.9.0, latest stable, HACS and hassfest. Immutable tag 0.6.1 points to d53216a; release workflow 39380457344 passed all four validation jobs before publish. GitHub confirms draft=false/prerelease=false and latest=0.6.1. The actual release install ZIP matches its published SHA256.

Before the update, exercised real cloud daily editing on an existing inactive winter profile: saved the unchanged Monday, changed 06:00 to 06:01, read back 06:01, restored 06:00 and compared every rendered row with the local backup. Also copied Monday to the already identical Tuesday and verified the destination rows. The active summer profile was never activated or modified by this programming test. No new household profiles/modes were created or permanently deleted; full CRUD is covered by the disposable HTTP service rather than a destructive production cleanup.

### Live 0.6.1 installation

Downloaded exact 0.6.1 through the existing HACS repository. HA configuration validation succeeded; the restart prompt reported no active automations/scripts. After startup and fresh unit communication, the panel retained Schedule and reported Off, with the bypass unchecked and caption “Bypass reportado: Apagado” (no stale pending request). The saved AirQ names/selections, live bedroom gas readings and filter countdown remained available.

### Live timed Manual → Schedule across restart

Applied Manual speed 0 with bypass off for four minutes, returning to vendor Schedule. The panel showed timed Manual and four minutes remaining. Restarted HA again after its prompt reported no running scripts/automations. On reconnect, the panel still selected Manual, target/reported speed remained Off, bypass remained off and the remaining time had decreased to one minute instead of restarting at four. Without another control action, it then selected Schedule, cleared the Manual target and reported equipment control Schedule/Off. The footer reports 0.6.1. This closes the live schedule-return/restart trial using UI and cloud telemetry; it does not independently measure airflow or the bypass actuator. Original Schedule ownership, off state and inactive-profile programming were restored.

HACS after both restarts reports downloaded version **0.6.1** and groups the repository under **Downloaded**, with no pending-update group for it. Existing normal-release installation/version handling remains intact.

## 0.6.2 follow-up found during final browser review

The retained console exposed a real ReferenceError when opening Profiles in 0.6.0: the active-profile marker used an undefined `b` after the integrated-controls refactor. This also affected 0.6.1. A failing test reproduced the exact ReferenceError by calling the real panel `content()` method. The corrected expression uses the loaded building's profile ID and the test verifies active/inactive profiles and escaping. Local verification now totals 146 Python and 26 frontend tests. The new optional categories field was trialled but the current hassfest image rejects it as an unsupported manifest key; it was removed to keep compatibility. HACS's missing-category warning is nonblocking. Deployment/browser confirmation follows after release.

### Additional live history observation

The machine-cloud History tab opens, but requesting samples returned the generic operation error both without dates and for an explicit local-date interval. This does not affect the HA Recorder AirQ charts, which continue loading. The public vendor bundle constructs the same chart unit/from/to query, but the live response contract could not be inspected through the existing HA UI. Opening the vendor site leads to its login page; no account session is already open there. Asked the owner to compare their own vendor History. Root cause remains unconfirmed; no permissive response parsing or invented samples were introduced. This remains an explicit pre-1.0.0 acceptance issue.

PR #14 and immutable tag 0.6.2 / 291ccf4 passed minimum/latest HA, HACS and hassfest before release workflow 39382378856 published the normal release. The downloaded release ZIP passes its published SHA256. Isolated browser exercised Profiles open/active marker/edit/save, Modes open/editor/cancel, Schedule open and History filters, with no JavaScript warnings/errors.

### Live 0.6.2 installation and Profiles acceptance

Downloaded exact 0.6.2 with HACS, passed HA configuration validation and restarted after the prompt reported no active scripts/automations. The real panel footer reports 0.6.2. Profiles opens, correctly marks the original summer profile active, and opens its editor. Saved the inactive winter profile with its unchanged original name; the vendor acknowledged the write and the reloaded list retained both names and original activation. Modes and its editor open; cancelled without writing. No new WifiModule JavaScript warnings/errors were observed during these interactions. After heartbeat warmup the equipment remained Schedule/Off with bypass off. No additional ventilation command was needed for this UI-only fix.
