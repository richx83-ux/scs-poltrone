# SCS Poltrone

<p align="center">
  <img src="images/logo.png" alt="SCS Poltrone" width="480" />
</p>

Home Assistant **custom integration** for SCS Poltrone BLE reclining sofas
(devices that show up as `ECBLE…` and are controlled by the Poltrone Android app).

**Versioning:** releases use Semantic Versioning `x.y.z` (see [CHANGELOG.md](CHANGELOG.md) and GitHub Releases).

Local control only — no cloud. Works with:

- A Bluetooth adapter on the Home Assistant host, **or**
- An **ESPHome Bluetooth Proxy** with **active connections** enabled

## Features

| Control | Entity | Notes |
|---------|--------|--------|
| All open / close | Cover | Pulses for configured seconds, then STOP |
| Footrest | Cover | Up / down + stop |
| Headrest | Cover | Open / close + stop |
| Lumbar | Cover | Open / close + stop |
| Massage | Select | Off / 1 / 2 / 3 |
| Heat | Select | Off / 1 / 2 / 3 |
| Memory 1 / 2 | Button | Recalls a position stored **on the chair** |
| Shortcuts (shared) | Button | User-defined one-press motor actions on **every** chair |
| RGB / LED | Light | Only when a **Linked accessory MAC** is set for that chair |
| Chair card | Lovelace | Interactive diagram — included with this integration |

## Lovelace chair card

Updating **SCS Poltrone** via HACS also installs the bundled card. After a **Home Assistant restart** (or reloading the SCS Poltrone integration), the module is registered automatically for storage-mode dashboards as a `type: module` resource at `/scs_poltrone/scs-poltrone-chair-card.js`.

### Add to a dashboard

1. Edit a dashboard → **Add card** → **Custom: SCS Poltrone Chair**  
   *(or Manual / YAML)*

```yaml
type: custom:scs-poltrone-chair-card
device_id: YOUR_DEVICE_ID
# optional title override:
# name: Living Room
```

`device_id` auto-maps that chair’s covers, Memory 1/2, shared shortcuts, and RGB (when present). Shortcuts show as a second toolbar row under Memory. You can also map entities explicitly:

```yaml
type: custom:scs-poltrone-chair-card
name: Richard
entities:
  cover_all: cover.richard_all
  cover_headrest: cover.richard_headrest
  cover_lumbar: cover.richard_lumbar
  cover_footrest: cover.richard_footrest
  memory_1: button.richard_memory_1
  memory_2: button.richard_memory_2
  shortcut_1: button.richard_nap      # optional — shared shortcuts
  shortcut_2: button.richard_sit
  light: light.richard_rgb   # omit if no linked accessory MAC
```

### If you see “Custom element not found: scs-poltrone-chair-card”

1. **HACS** → update **SCS Poltrone** to **0.8.5+** (confirm the version in HACS)
2. **Restart Home Assistant** (Settings → System → Restart) — required so the integration can rewrite the Dashboard Resource
3. Hard-refresh the dashboard (Ctrl/Cmd+Shift+R) or clear the frontend cache / service worker
4. Confirm the resource is **exactly** the current version (stale `?v=` is a common failure):
   - **Storage-mode:** Settings → Dashboards → ⋮ → **Resources**
   - Expected: `/scs_poltrone/scs-poltrone-chair-card.js?v=0.8.5` · type **JavaScript Module**
   - If you still see `?v=0.8.1`…`?v=0.8.4`, `&src=extra`, or a bare URL with no `?v=`:
     1. Edit that resource → set URL to `/scs_poltrone/scs-poltrone-chair-card.js?v=0.8.5` → save, **or** delete it and **Add resource** with that URL / JavaScript Module
     2. Remove any **duplicate** `scs-poltrone-chair-card.js` rows (keep one)
     3. Hard-refresh again
5. Optional: open `http://HOME_ASSISTANT:8123/scs_poltrone/scs-poltrone-chair-card.js` — source must load (not 404). The console banner should include **`0.8.5 registered`**
6. Browser console (F12) after hard-refresh — scoped registry must succeed:
   ```js
   customElements.get('scs-poltrone-chair-card')  // must be a constructor, not undefined
   window.customCards.map(c => c.type)            // includes scs-poltrone-chair-card
   ```
   - Look for `SCS-POLTRONE-CHAIR-CARD 0.8.5 registered`
   - Optional heal line: `re-defined … after customElements registry swap`
   - No red `Failed to load Lovelace resource …/scs-poltrone-chair-card.js`

**YAML-mode Lovelace:** add the resource once under your lovelace YAML (0.8.3+ does **not** inject `extra_module_url`):

```yaml
resources:
  - url: /scs_poltrone/scs-poltrone-chair-card.js?v=0.8.5
    type: module
```

## Multiple chairs

Each sofa is a **separate** config entry keyed by its **primary** Bluetooth MAC.

1. Add **SCS Poltrone** once per chair
2. When prompted, give it a friendly name (e.g. `Living Room`, `Sofa Left`)
3. Each chair appears as its own device with its own covers / selects / memory buttons

### Linked accessory MAC (RGB)

Some chairs expose a second ECBLE radio for lighting / extras (different MAC, same product family).

1. Open the chair entry → **Configure**
2. Set **Linked accessory MAC** (pick from discovery or paste, e.g. `DC:32:62:51:3A:25`)
3. Motors / massage / heat / memory / shortcuts stay on the primary MAC
4. The **RGB light entity is created only when this field is populated** for that chair
5. Both radios appear as **one** Home Assistant device

Do not add the accessory MAC as its own integration entry — link it on the chair instead.
Clear the linked MAC (or leave it empty) — the RGB entity is removed automatically on reload, including leftover Unavailable registry entries.

### Motor pulse duration

Cover open/close sends the motor command for a fixed number of seconds, then STOP.

1. Settings → Devices & services → **SCS Poltrone** → your chair → **Configure**
2. Set **Motor pulse duration (seconds)** (1–30; default **12**)
3. Raise toward 10–15 if full recliner travel stops short; lower if moves overshoot

You can still press the cover **Stop** entity/service early to end motion.

Target a specific chair by using that device’s entities
(for example `button.living_room_memory_1`, `light.living_room_rgb`).

### Shared shortcut buttons

Shortcuts are **global**: configure them once (on any chair’s Configure UI) and the same shortcut buttons appear on **every** chair.

1. Settings → Devices & services → **SCS Poltrone** → any chair → **Configure**
2. Fill shortcut rows with:
   - **Name** (entity display name)
   - **Action** (`all/headrest/lumbar/footrest` open/close where applicable)
   - **Duration** (seconds, 1–30)
3. Leave a shortcut name empty to disable that row.
4. Save — sibling chairs reload so their shortcut buttons stay in sync.

Pressing a shortcut button sends: **start action → wait configured seconds → STOP** on that chair’s primary radio.
This does not change normal cover behavior or per-chair motor pulse duration.


### Upgrade notes

- **0.8.5:** Chair card shows shared shortcut buttons (toolbar row under Memory) and fixes dead open/close / Memory / Stop / RGB service calls.
- **0.8.0:** Chair card is included with the integration — no separate frontend repository. Add `custom:scs-poltrone-chair-card` to a dashboard after update + restart.
- **0.7.5:** Reloading (or updating) automatically removes leftover Unavailable telemetry sensors from earlier 0.7.2/0.7.3 builds (`*_motion`, `telemetry_capability`).
- **0.7.6:** Chairs without a Linked accessory MAC no longer keep an RGB light. Updating/reloading (or clearing the linked MAC in Configure) removes leftover Unavailable RGB entities automatically.

## Requirements

- Home Assistant 2024.1+
- [Bluetooth](https://www.home-assistant.io/integrations/bluetooth/) integration
- A path that can open **GATT connections**:
  - Local adapter, or
  - ESPHome Bluetooth Proxy with active connections (`active: true`)

> Advertisement-only / passive scanners are **not** enough — this sofa needs a real GATT write.

While Home Assistant is connected, the Poltrone phone app usually cannot control the sofa (and the reverse). Disconnect one before using the other.

## Install (HACS)

1. HACS → Integrations → ⋮ → **Custom repositories**
2. Add `https://github.com/richx83-ux/scs-poltrone` as category **Integration**
3. Install **SCS Poltrone**
4. Restart Home Assistant
5. Settings → Devices & services → **Add integration** → **SCS Poltrone**

## Manual install

Copy `custom_components/scs_poltrone` into your HA `custom_components` folder, restart, then add the integration from the UI.

## Setup

1. Make sure Bluetooth (and any proxy) is working in HA
2. Put the sofa in range and ensure the phone app is **disconnected**
3. Add **SCS Poltrone** — pick a discovered `ECBLE*` device (or enter the MAC), then set a friendly name
4. Repeat for each additional chair

## Protocol notes

GATT write characteristic `6e403588-b5a3-f393-e0a9-e50e24dcca9e`  
8-byte frame: `[seq][type][ctrl_lo][ctrl_hi][param×4]`

Reverse-engineered from Poltrone app traffic and validated on-device.

Memory recall codes: `554` (Memory 1), `552` (Memory 2).  
RGB (accessory): set `4162`, apply `4163`, follow-up `4133` — param `(rgb24 << 8) | brightness`.

## Quality scale

This is a **custom** (community) integration — not part of Home Assistant Core.
It aims for Bronze-style practices: UI config flow, docs, and basic tests.

## License

MIT
