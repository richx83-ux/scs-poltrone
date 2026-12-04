"""Constants for SCS Poltrone."""

from __future__ import annotations

DOMAIN = "scs_poltrone"

# Optional second BLE radio for RGB / extras on the same chair
CONF_LINKED_ADDRESS = "linked_address"
# How long open/close motor commands transmit before STOP (seconds)
CONF_MOTION_SECONDS = "motion_seconds"
# Shared shortcut buttons (name/action/duration) — domain storage key / legacy entry key
CONF_SHORTCUTS = "shortcuts"

SERVICE_UUID = "6e403587-b5a3-f393-e0a9-e50e24dcca9e"
WRITE_CHAR_UUID = "6e403588-b5a3-f393-e0a9-e50e24dcca9e"
NOTIFY_CHAR_UUID = "6e403589-b5a3-f393-e0a9-e50e24dcca9e"

LOCAL_NAME_STARTSWITH = "ECBLE"

# Packet type for motor / comfort commands
CMD_TYPE_CONTROL = 1
CMD_TYPE_ALT = 2
CMD_TYPE_HANDSHAKE = 3
# Second radio / channel B in Poltrone app (utils.c.d / f8964t)
CMD_TYPE_SECONDARY = 9

# Motors (hold-to-move; send CTRL_STOP on release)
CTRL_STOP = 1
CTRL_ALL_OPEN = 272  # 0x0110
CTRL_ALL_CLOSE = 273  # 0x0111
CTRL_HEADREST_OPEN = 257  # 0x0101
CTRL_HEADREST_CLOSE = 258  # 0x0102
CTRL_LUMBAR_OPEN = 261  # 0x0105
CTRL_LUMBAR_CLOSE = 262  # 0x0106
CTRL_FOOTREST_UP = 265  # 0x0109
CTRL_FOOTREST_DOWN = 266  # 0x010A

# Massage family A (validated)
CTRL_MASSAGE_OFF = 544  # 0x0220
CTRL_MASSAGE_1 = 546  # 0x0222
CTRL_MASSAGE_2 = 547  # 0x0223
CTRL_MASSAGE_3 = 548  # 0x0224

# Heat levels
CTRL_HEAT_OFF = 28672  # 0x7000
CTRL_HEAT_1 = 28673  # 0x7001
CTRL_HEAT_2 = 28674  # 0x7002
CTRL_HEAT_3 = 28675  # 0x7003

# Memory recall (stored on the chair; Poltrone J0 / H0)
CTRL_MEMORY_1 = 554  # 0x022A
CTRL_MEMORY_2 = 552  # 0x0228

# RGB / LED (main Poltrone family, not model 5002)
# Simple LED toggles used by sofa "led_status" buttons:
CTRL_RGB_SIMPLE_OFF = 1280  # 0x0500
CTRL_RGB_SIMPLE_ON = 1281  # 0x0501
# Colour path from NewRGBActivity / sofa LED resume:
CTRL_RGB_SET = 4162  # 0x1042  param = (rgb << 8) | brightness
CTRL_RGB_APPLY = 4163  # 0x1043
CTRL_RGB_FOLLOWUP = 4133  # 0x1025  param often 4162 (enable) or 4163 (after apply)
CTRL_RGB_POWER = 4129  # 0x1021
CTRL_RGB_POWER_ALT = 4131  # 0x1023

MASSAGE_OPTIONS = {
    "off": CTRL_MASSAGE_OFF,
    "1": CTRL_MASSAGE_1,
    "2": CTRL_MASSAGE_2,
    "3": CTRL_MASSAGE_3,
}

HEAT_OPTIONS = {
    "off": CTRL_HEAT_OFF,
    "1": CTRL_HEAT_1,
    "2": CTRL_HEAT_2,
    "3": CTRL_HEAT_3,
}

# Full recliner travel often needs ~10–15s of continuous transmit.
DEFAULT_MOTION_SECONDS = 12
MOTION_SECONDS_MIN = 1
MOTION_SECONDS_MAX = 30
CONNECTION_TIMEOUT = 15.0

SHORTCUTS_MAX = 4
SHORTCUT_DURATION_MIN = 1
SHORTCUT_DURATION_MAX = 30
SHORTCUT_DURATION_DEFAULT = DEFAULT_MOTION_SECONDS

SHORTCUT_ACTIONS = {
    "all_open": CTRL_ALL_OPEN,
    "all_close": CTRL_ALL_CLOSE,
    "footrest_up": CTRL_FOOTREST_UP,
    "footrest_down": CTRL_FOOTREST_DOWN,
    "headrest_open": CTRL_HEADREST_OPEN,
    "headrest_close": CTRL_HEADREST_CLOSE,
    "lumbar_open": CTRL_LUMBAR_OPEN,
    "lumbar_close": CTRL_LUMBAR_CLOSE,
}

SHORTCUT_ACTION_LABELS = {
    "all_open": "All open",
    "all_close": "All close",
    "footrest_up": "Footrest up",
    "footrest_down": "Footrest down",
    "headrest_open": "Headrest open",
    "headrest_close": "Headrest close",
    "lumbar_open": "Lumbar open",
    "lumbar_close": "Lumbar close",
}
