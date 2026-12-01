# SCS Poltrone

Home Assistant **custom integration** for SCS Poltrone BLE reclining sofas
(devices that show up as `ECBLE…` and are controlled by the Poltrone Android app).

Local control only — no cloud. Works with:

- A Bluetooth adapter on the Home Assistant host, **or**
- An **ESPHome Bluetooth Proxy** with **active connections** enabled

## Features

| Control | Entity | Notes |
|---------|--------|--------|
| All open / close | Cover | Hold-style: open/close starts motion, stop ends it |
| Footrest | Cover | Up / down + stop |
| Headrest | Cover | Open / close + stop |
| Lumbar | Cover | Open / close + stop |
| Massage | Select | Off / 1 / 2 / 3 |
| Heat | Select | Off / 1 / 2 / 3 |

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
3. Add **SCS Poltrone** — discovered `ECBLE*` devices should appear, or enter the MAC manually

## Protocol notes

GATT write characteristic `6e403588-b5a3-f393-e0a9-e50e24dcca9e`  
8-byte frame: `[seq][type][ctrl_lo][ctrl_hi][param×4]`

Reverse-engineered from Poltrone app traffic and validated on-device.

## Quality scale

This is a **custom** (community) integration — not part of Home Assistant Core.
It aims for Bronze-style practices: UI config flow, docs, and basic tests.

## License

MIT
