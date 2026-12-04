# Changelog

All notable changes to this project are documented in this file.

Versions use **Semantic Versioning** (`MAJOR.MINOR.PATCH` / `x.y.z`).
GitHub Releases are tagged as `x.y.z` (no `v` prefix) so HACS can show the same version.

## [0.7.3] - 2026-12-04

### Fixed
- Regressed startup crash in 0.7.2: `SCSPoltroneDevice` now declares its telemetry listener storage as a dataclass field compatible with `slots=True` (`_listeners`), fixing setup for all config entries

## [0.7.2] - 2026-12-04

### Changed
- Release bump to `0.7.2` for telemetry rollout stabilization

## [0.7.1] - 2026-12-04

### Fixed
- Added config-entry migration to version 2 so existing installs reliably reload with the telemetry sensor platform after upgrade
- Clarified upgrade path for existing entries: restart Home Assistant (or reload each SCS Poltrone entry) to materialize new telemetry entities

## [0.7.0] - 2026-12-04

### Added
- Motor telemetry model and sensors:
  - Per-axis movement state (`opening` / `closing` / `stopped`)
  - Telemetry capability sensor showing notify-backed vs command-fallback confidence
- Notify payload decoding for movement control frames (`257/258`, `261/262`, `265/266`, `272/273`, `1`)

### Changed
- Cover entities now expose movement state attributes and update live from notifications when present

### Notes
- Absolute numeric position is still unavailable: current notify payloads do not expose a stable position byte/counter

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
