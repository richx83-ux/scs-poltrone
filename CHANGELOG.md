# Changelog

All notable changes to this project are documented in this file.

Versions use **Semantic Versioning** (`MAJOR.MINOR.PATCH` / `x.y.z`).
GitHub Releases are tagged as `x.y.z` (no `v` prefix) so HACS can show the same version.

## [0.8.5] - 2026-12-05

### Added
- Chair card exposes **shared shortcut** buttons (same integration shortcuts, available on every chair)
- Auto-map shortcuts from `device_id` via entity registry `unique_id` (`_shortcut_1`…`_shortcut_4`), with fallback to non-memory buttons on the device — same pattern as Memory
- Shortcut pills render as a **second toolbar row under Memory** / Stop / RGB

### Fixed
- Card controls that looked dead (zone open/close, Memory, Stop, RGB): service calls now pass the entity in `callService` **target** (`cover.open_cover` / `close_cover` / `stop_cover`, `button.press`, `light.turn_on` / `turn_off` with `rgb_color`)
- Full DOM rebuild on every `hass` state tick was canceling in-progress clicks; the card now keeps a stable DOM and only patches dynamic bits (title / RGB active state / shortcut labels)

### Changed
- Manifest / card banner version `0.8.5`; Lovelace resource cache-bust `?v=0.8.5`

### Notes
- Lovelace-only module registration from 0.8.3 is unchanged (no `add_extra_js_url`)

## [0.8.4] - 2026-12-05

### Changed
- Chair card visual polish toward the leather recliner concept: charcoal side-view illustration with soft lighting, contour-following teal hotspots (no schematic rectangles), teal circular open/close controls, cleaner zone labels
- Subtle press / motion feedback on zones and toolbar chips
- Theme-aware surfaces using Home Assistant card CSS variables (light and dark themes)
- Manifest / card banner version `0.8.4`; Lovelace resource cache-bust `?v=0.8.4`

### Notes
- Lovelace-only module registration from 0.8.3 is unchanged (no `add_extra_js_url`)

## [0.8.3] - 2026-12-05

### Fixed
- Chair card still missing from the scoped `customElements` registry after 0.8.2 when `add_extra_js_url` raced HA’s polyfill (`frontend#52960` / `#54444`)
- Root cause: dual load paths (Lovelace resource **and** `extra_module_url`) still allowed a pre-polyfill define into the **native** registry; dashboards then called `customElements.get('scs-poltrone-chair-card')` on the scoped registry and got `undefined`
- **Aggressive fix:** register **only** a Lovelace `type: module` Dashboard Resource — do **not** call `add_extra_js_url` (HA loads dashboard resources after the polyfill)
- Card JS uses the working HACS `defineElement` pattern (multiple-entity-row): define immediately, re-verify after `whenDefined('home-assistant')` + bounded poll, re-define the **same** constructor into the winning registry
- Stale / duplicate Dashboard Resources (`?v=0.8.1`, `?v=0.8.2`, `&src=extra`) are updated or removed so the live URL is `?v=0.8.3`

### Changed
- Manifest version `0.8.3`
- YAML-mode Lovelace must add the module resource manually (documented); no silent `extra_module_url` fallback

## [0.8.2] - 2026-12-04

### Fixed
- Chair card custom element stuck as “Custom element doesn't exist” even when `/scs_poltrone/scs-poltrone-chair-card.js` returned **200** and the Dashboard Resource existed
- Root cause: HA 2026.8+ scoped `customElements` registry race (`frontend#52960`). `add_extra_js_url` could define the card into the **native** registry before the polyfill swap; the same module URL then did not re-run for the Lovelace resource, so dashboards never saw the definition
- Card JS now self-heals: re-defines into the winning registry after `window.customElements` identity changes (and on `home-assistant` boot signal)
- Lovelace resource URL (`?v=…`) and extra-module URL (`?v=…&src=extra`) are distinct so both load paths can evaluate the module
- Static path also registers the exact file URL; real static-path failures are logged instead of being mistaken for “already registered”

### Changed
- Manifest version `0.8.2`

## [0.8.1] - 2026-12-04

### Fixed
- Chair card JS is registered from **both** `async_setup` and `async_setup_entry`, so a config-entry reload after HACS update restores `/scs_poltrone/scs-poltrone-chair-card.js` even when the domain setup path did not re-run
- Lovelace **storage-mode** now force-loads the resource collection and creates/updates a `type: module` Dashboard Resource (WebRTC-style); `add_extra_js_url` alone was not enough for the card picker / YAML editor (“Custom element not found: scs-poltrone-chair-card”)
- Defer resource ensure until `homeassistant_started` when setup runs before Lovelace storage is ready

### Changed
- Manifest version `0.8.1`

## [0.8.0] - 2026-12-04

### Added
- **Lovelace chair card** shipped with the integration (`custom:scs-poltrone-chair-card`)
- Interactive side-view recliner with tappable headrest / lumbar / full seat / footrest zones (open/close)
- Memory 1, Memory 2, Stop, and optional RGB swatches when a light entity is configured
- Card editor: pick a SCS Poltrone **device** to auto-map entities, or set covers / memory / light manually
- Frontend resource auto-registered on integration setup (`/scs_poltrone/scs-poltrone-chair-card.js`)

### Changed
- Manifest version `0.8.0`; dependencies now include `frontend`, `http`, and `lovelace`

## [0.7.6] - 2026-12-04

### Fixed
- When **Linked accessory MAC** is empty, leftover RGB light entity-registry entries are removed automatically on setup / options reload / migrate (same pattern as 0.7.5 telemetry cleanup)
- Clearing the linked MAC via **Configure** drops the RGB entity without manual cleanup

### Changed
- RGB create gate strengthened: light is not exposed unless linked accessory MAC is set on the config entry
- Config entry schema version bumped to `4` for the RGB registry cleanup migration
- Manifest version `0.7.6`

## [0.7.5] - 2026-12-04

### Fixed
- On setup/migrate, automatically remove orphaned telemetry sensor entity-registry entries (`*_motion`, `*_telemetry_capability`) left Unavailable after 0.7.4
- Also purge matching deleted-entity unique_ids so leftovers cannot linger

### Changed
- Config entry schema version bumped to `3` for the telemetry registry cleanup migration
- Manifest version `0.7.5`

## [0.7.4] - 2026-12-04

### Removed
- Motor telemetry approach aborted: motion/telemetry sensors, notify-based movement state on covers, and related platform/docs are gone (entities that stayed `unknown` are no longer created)
- After upgrade, leftover `*_motion` / `telemetry_capability` entities could remain Unavailable until removed (automatic cleanup added in 0.7.5)

### Added
- **Shared/global shortcuts store**: shortcuts configured on any chair apply to **all** chairs (Configure UI unchanged)

### Changed
- RGB light entity is created **only when Linked accessory MAC is populated** for that chair
- Manifest version `0.7.4`

## [0.7.3] - 2026-12-04

### Fixed
- Regressed startup crash in 0.7.2: `SCSPoltroneDevice` telemetry listener storage (`_listeners`) compatible with `slots=True`

## [0.7.2] - 2026-12-04

### Added
- Experimental motor telemetry sensors and notify parsing (later removed in 0.7.4)

## [0.7.1] - 2026-12-04

### Changed
- Release alignment after per-chair shortcut feature; config-entry migration for platform reload

## [0.7.0] - 2026-12-04

### Added
- Configurable **shortcut buttons** in Configure options (up to 4), each with name, action, and duration
- Shortcut buttons execute in one press: start action, hold for configured duration, then STOP

## [0.6.0] - 2026-12-03

### Added
- Configurable **motor pulse duration** (`motion_seconds`, 1–30, default 12) via chair **Configure** options — open/close covers transmit for that many seconds before STOP (full travel is often 10–15s)

## [0.5.2] - 2026-12-01

### Fixed
- Colour uses **model 5002 preset indices** on the linked accessory (`1281`/`1295` with `(index<<8)|brightness`) — live-validated (red/green)
- HA RGB is mapped to nearest phone preset (red/green/blue/yellow/teal/purple/white)

## [0.5.1] - 2026-12-01

### Fixed
- Colour matches phone **NewRGBActivity**: enable `4133:4162` then `4162`/`4163` only (removed simple `1281` which blocked colour mode)
- Scale HA colours/brightness into the app preset range (`0xCC` channels, brightness ~30)

## [0.5.0] - 2026-12-01

### Fixed
- On + colour now share **one GATT session** per radio (reconnect-between-commands made on work and colour fail)

## [0.4.9] - 2026-12-01

### Fixed
- Colour commands to the linked accessory also use Poltrone packet **type 9** (second radio / `utils.c.d`), not only type 1
- On/off stay on type 1 `1281`/`1280`; colour is applied afterward on primary (type 1) and accessory (type 1 + 9)

## [0.4.8] - 2026-12-01

### Fixed
- RGB **off** is only `1280` + `4163:0` — removed `4133:4163` follow-up that was turning the LED back on
- RGB **on/colour** no longer sends bare `1281:0` before colour (that latched default and ignored colour)
- Colour writes try both wire packs (`[br][B][G][R]` and `[br][R][G][B]`)

## [0.4.7] - 2026-12-01

### Fixed
- RGB **off** now includes sofa `led_status` off (`1280`) plus NewRGB/RGB1 power-down codes
- RGB **colour picker** uses set/apply (`4162`/`4163`) and RGB1 colour codes instead of only the cold power-on sequence

## [0.4.6] - 2026-12-01

### Fixed
- RGB writes go to **every** radio (primary + linked). First-success-wins skipped the chair when the accessory ACK’d without driving LEDs
- Also send `RGB1Activity` colour path (`1281`/`1295` with packed colour) alongside NewRGB

## [0.4.5] - 2026-12-01

### Fixed
- RGB sequence matches Poltrone `NewRGBActivity` (enable → set → apply → follow-up)
- RGB targets **linked accessory first**, then **primary fallback**; first success wins (unreachable accessory no longer blocks the light)

## [0.4.4] - 2026-12-01

### Fixed
- RGB commands go to the **primary chair MAC** first (live GATT confirmed colour there); linked accessory is best-effort only and no longer blocks the light when unreachable

## [0.4.3] - 2026-12-01

### Fixed
- Linked accessory MACs are excluded from Add / Bluetooth discovery (cannot be added as a fifth chair)

## [0.4.2] - 2026-12-01

### Fixed
- RGB commands target the **linked accessory MAC** when configured (chair primary kept for motors)
- RGB sequence/gaps aligned with live GATT writes from the laptop BLE tool

## [0.4.1] - 2026-12-01

### Fixed
- RGB turn-on sequence now matches Poltrone (LED on + enable + set + apply)
- RGB commands are sent to the primary chair MAC as well as any linked accessory

## [0.4.0] - 2026-12-01

### Added
- Linked accessory MAC per chair (options) for RGB / extras on a second radio
- RGB light entity routed to the linked MAC; motors stay on the primary MAC
- One HA device spanning both MACs when linked

## [0.3.0] - 2026-12-01

### Added
- Memory 1 / Memory 2 button entities (chair-side recall)
- Friendly chair naming during setup and via Configure options
- Integration logo assets (`icon.png`, `images/logo.png`)

### Changed
- Versioning standardized on `x.y.z` GitHub Releases for HACS

## [0.2.0] - 2026-12-01

### Added
- Memory buttons and friendly multi-chair naming (pre-release commit)

## [0.1.0] - 2026-12-01

### Added
- Initial custom integration: covers, massage/heat selects, BLE proxy support
