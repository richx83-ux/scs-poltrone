/**
 * SCS Poltrone interactive chair Lovelace card.
 * Bundled with the scs_poltrone integration — no separate HACS frontend install.
 */
(() => {
  const CARD_VERSION = "0.8.5";
  const CARD_TYPE = "scs-poltrone-chair-card";
  const EDITOR_TYPE = "scs-poltrone-chair-card-editor";
  const DOMAIN = "scs_poltrone";
  const SHORTCUT_SLOTS = [1, 2, 3, 4];

  const ENTITY_KEYS = [
    "cover_all",
    "cover_headrest",
    "cover_lumbar",
    "cover_footrest",
    "memory_1",
    "memory_2",
    "light",
    "shortcut_1",
    "shortcut_2",
    "shortcut_3",
    "shortcut_4",
  ];

  const UNIQUE_SUFFIX = {
    cover_all: "_all",
    cover_headrest: "_headrest",
    cover_lumbar: "_lumbar",
    cover_footrest: "_footrest",
    memory_1: "_memory_1",
    memory_2: "_memory_2",
    light: "_rgb",
    shortcut_1: "_shortcut_1",
    shortcut_2: "_shortcut_2",
    shortcut_3: "_shortcut_3",
    shortcut_4: "_shortcut_4",
  };

  const ENTITY_ID_HINT = {
    cover_all: ["_all", ".all"],
    cover_headrest: ["headrest"],
    cover_lumbar: ["lumbar"],
    cover_footrest: ["footrest"],
    memory_1: ["memory_1", "memory-1"],
    memory_2: ["memory_2", "memory-2"],
    light: ["_rgb", ".rgb"],
    // Entity ids are usually the shortcut *name*; unique_id match is preferred.
    shortcut_1: ["_shortcut_1", "shortcut_1", "shortcut-1"],
    shortcut_2: ["_shortcut_2", "shortcut_2", "shortcut-2"],
    shortcut_3: ["_shortcut_3", "shortcut_3", "shortcut-3"],
    shortcut_4: ["_shortcut_4", "shortcut_4", "shortcut-4"],
  };

  const RGB_PRESETS = [
    { name: "Warm", rgb: [255, 160, 96] },
    { name: "Mint", rgb: [96, 220, 168] },
    { name: "Sky", rgb: [96, 176, 255] },
    { name: "Soft", rgb: [200, 176, 232] },
  ];

  function fireEvent(node, type, detail = {}, options = {}) {
    const event = new Event(type, {
      bubbles: options.bubbles !== undefined ? options.bubbles : true,
      cancelable: Boolean(options.cancelable),
      composed: options.composed !== undefined ? options.composed : true,
    });
    event.detail = detail;
    node.dispatchEvent(event);
    return event;
  }

  function deviceEntityList(hass, deviceId, registryList) {
    if (Array.isArray(registryList) && registryList.length) {
      return registryList.filter((entry) => entry && entry.device_id === deviceId);
    }
    if (hass && hass.entities) {
      return Object.values(hass.entities).filter(
        (entry) => entry && entry.device_id === deviceId
      );
    }
    return [];
  }

  function resolveEntities(hass, config, registryList) {
    const mapped = { ...(config.entities || {}) };
    const deviceId = config.device_id;
    if (!hass || !deviceId) {
      return mapped;
    }

    const deviceEntities = deviceEntityList(hass, deviceId, registryList);
    if (!deviceEntities.length) {
      return mapped;
    }

    for (const key of ENTITY_KEYS) {
      if (mapped[key]) continue;
      const suffix = UNIQUE_SUFFIX[key];
      const hints = ENTITY_ID_HINT[key] || [];
      const match = deviceEntities.find((entry) => {
        const uid = (entry.unique_id || "").toLowerCase();
        const eid = (entry.entity_id || "").toLowerCase();
        if (suffix && uid.endsWith(suffix)) return true;
        // Avoid treating "*_all" substring matches on unrelated ids when
        // unique_id is missing — require a domain-aware entity_id tip.
        return hints.some((hint) => eid.includes(hint));
      });
      if (match) mapped[key] = match.entity_id;
    }

    // Shared shortcuts are named by the user (e.g. button.sofa_nap), so
    // entity_id hints often miss. Fall back to non-memory buttons on device.
    fillShortcutSlots(mapped, deviceEntities);
    return mapped;
  }

  function fillShortcutSlots(mapped, deviceEntities) {
    const used = new Set(
      ENTITY_KEYS.map((key) => mapped[key]).filter(Boolean)
    );
    const byUnique = deviceEntities
      .filter((entry) => {
        const uid = (entry.unique_id || "").toLowerCase();
        const match = uid.match(/_shortcut_(\d+)$/);
        return match && !used.has(entry.entity_id);
      })
      .sort((a, b) => {
        const sa = Number((a.unique_id.match(/_shortcut_(\d+)/i) || [])[1] || 99);
        const sb = Number((b.unique_id.match(/_shortcut_(\d+)/i) || [])[1] || 99);
        return sa - sb;
      });

    for (const entry of byUnique) {
      const slot = Number((entry.unique_id.match(/_shortcut_(\d+)/i) || [])[1]);
      if (!SHORTCUT_SLOTS.includes(slot)) continue;
      const key = `shortcut_${slot}`;
      if (!mapped[key]) {
        mapped[key] = entry.entity_id;
        used.add(entry.entity_id);
      }
    }

    const missing = SHORTCUT_SLOTS.filter((slot) => !mapped[`shortcut_${slot}`]);
    if (!missing.length) return;

    const leftovers = deviceEntities
      .filter((entry) => {
        const eid = (entry.entity_id || "").toLowerCase();
        if (!eid.startsWith("button.")) return false;
        if (used.has(entry.entity_id)) return false;
        if (eid.includes("memory")) return false;
        if (entry.platform && entry.platform !== DOMAIN) return false;
        return true;
      })
      .sort((a, b) => (a.entity_id || "").localeCompare(b.entity_id || ""));

    leftovers.forEach((entry, idx) => {
      if (idx >= missing.length) return;
      mapped[`shortcut_${missing[idx]}`] = entry.entity_id;
      used.add(entry.entity_id);
    });
  }

  function entityStructureSignature(entities) {
    return ENTITY_KEYS.map((key) => entities[key] || "").join("|");
  }

  function deviceTitle(hass, config, entities) {
    if (config.name) return config.name;
    if (hass && config.device_id && hass.devices && hass.devices[config.device_id]) {
      return hass.devices[config.device_id].name_by_user || hass.devices[config.device_id].name;
    }
    const sample = entities.cover_all || entities.cover_footrest || entities.memory_1;
    if (sample && hass && hass.states[sample]) {
      return hass.states[sample].attributes.friendly_name?.replace(
        /\s+(All|Footrest|Headrest|Lumbar|Memory\s*\d+|RGB)$/i,
        ""
      );
    }
    return "SCS Poltrone";
  }

  const CARD_STYLES = `
    :host {
      --scs-accent: #2bb8a8;
      --scs-accent-deep: #1f9a8c;
      --scs-accent-glow: rgba(43, 184, 168, 0.45);
      --scs-ink: var(--primary-text-color, #2a2e34);
      --scs-muted: var(--secondary-text-color, #7a8088);
      --scs-surface: var(--ha-card-background, var(--card-background-color, #f3f1ed));
      --scs-chip: color-mix(in srgb, var(--scs-surface) 82%, var(--scs-ink) 6%);
      --scs-chip-border: color-mix(in srgb, var(--scs-ink) 10%, transparent);
      --scs-underline: color-mix(in srgb, #c4a574 55%, var(--scs-muted));
      display: block;
    }
    ha-card {
      display: block;
      background:
        radial-gradient(ellipse 80% 55% at 72% 18%, color-mix(in srgb, var(--scs-accent) 7%, transparent), transparent 60%),
        radial-gradient(ellipse 70% 50% at 28% 88%, color-mix(in srgb, var(--scs-ink) 4%, transparent), transparent 55%),
        linear-gradient(168deg,
          color-mix(in srgb, var(--scs-surface) 88%, white) 0%,
          var(--scs-surface) 48%,
          color-mix(in srgb, var(--scs-surface) 92%, var(--scs-ink) 4%) 100%);
      border-radius: var(--ha-card-border-radius, 18px);
      overflow: hidden;
      box-shadow: var(--ha-card-box-shadow, 0 10px 32px color-mix(in srgb, var(--scs-ink) 10%, transparent));
      color: var(--scs-ink);
      font-family: "Segoe UI", "Helvetica Neue", system-ui, sans-serif;
      border: 1px solid color-mix(in srgb, var(--scs-ink) 6%, transparent);
    }
    .wrap {
      padding: 18px 18px 16px;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }
    .brand-row {
      display: flex;
      align-items: flex-start;
      gap: 10px;
    }
    .brand-mark {
      width: 30px;
      height: 30px;
      margin-top: 2px;
      border-radius: 9px;
      background: color-mix(in srgb, var(--scs-accent) 14%, transparent);
      color: var(--scs-accent);
      display: grid;
      place-items: center;
      flex-shrink: 0;
    }
    .brand-mark svg { width: 18px; height: 18px; }
    .brand-copy { min-width: 0; flex: 1; }
    .brand {
      font-size: 0.78rem;
      letter-spacing: 0.02em;
      color: var(--scs-muted);
      font-weight: 500;
      line-height: 1.2;
    }
    .title {
      font-size: 1.55rem;
      font-weight: 700;
      line-height: 1.15;
      margin: 4px 0 0;
      border-bottom: 1.5px solid var(--scs-underline);
      padding-bottom: 10px;
      display: inline-block;
      min-width: 42%;
    }
    .stage {
      position: relative;
      border-radius: 16px;
      background:
        radial-gradient(ellipse at 55% 78%, color-mix(in srgb, var(--scs-ink) 7%, transparent), transparent 52%),
        radial-gradient(ellipse at 48% 30%, color-mix(in srgb, white 18%, transparent), transparent 55%);
      padding: 4px 0 2px;
      min-height: 268px;
    }
    .chair-svg {
      width: 100%;
      height: auto;
      display: block;
      max-height: 300px;
    }
    .part {
      transform-box: fill-box;
      transform-origin: center;
      transition: transform 0.38s cubic-bezier(0.22, 1, 0.36, 1), filter 0.28s ease;
    }
    .part.is-active {
      filter: drop-shadow(0 0 8px var(--scs-accent-glow));
    }
    .part.headrest.is-open { transform: translateY(-5px) rotate(-2.5deg); }
    .part.headrest.is-close { transform: translateY(3px) rotate(1.5deg); }
    .part.lumbar.is-open { transform: translateX(3px) scaleX(1.025); }
    .part.lumbar.is-close { transform: translateX(-2px) scaleX(0.985); }
    .part.footrest.is-open { transform: translate(7px, -3px) rotate(-3deg); }
    .part.footrest.is-close { transform: translate(-4px, 3px) rotate(2deg); }
    .part.full.is-open { transform: translateY(-3px) rotate(-1.2deg); }
    .part.full.is-close { transform: translateY(2px) rotate(1deg); }

    .hotspot {
      fill: transparent;
      stroke: var(--scs-accent);
      stroke-width: 2.2;
      stroke-linejoin: round;
      stroke-linecap: round;
      opacity: 0.9;
      cursor: pointer;
      filter: drop-shadow(0 0 3.5px var(--scs-accent-glow));
      transition: opacity 0.2s ease, stroke-width 0.2s ease, fill 0.2s ease;
    }
    .hotspot:hover, .hotspot:focus {
      opacity: 1;
      stroke-width: 2.8;
      fill: color-mix(in srgb, var(--scs-accent) 8%, transparent);
      outline: none;
    }
    .hotspot.is-busy {
      animation: pulse-stroke 0.9s ease-in-out 2;
    }
    @keyframes pulse-stroke {
      0%, 100% { opacity: 0.8; }
      50% { opacity: 1; stroke-width: 3.4; }
    }

    .controls-layer {
      position: absolute;
      inset: 0;
      pointer-events: none;
    }
    .zone {
      position: absolute;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 5px;
      pointer-events: auto;
      transform: translate(0, -50%);
    }
    /* Float controls in clear space to the right of each contour */
    .zone.headrest { left: 48%; top: 14%; }
    .zone.lumbar { left: 46%; top: 42%; }
    .zone.full { left: 58%; top: 86%; }
    .zone.footrest { left: 84%; top: 56%; }

    .zone-label {
      font-size: 0.58rem;
      font-weight: 700;
      letter-spacing: 0.11em;
      color: var(--scs-muted);
      text-transform: uppercase;
      line-height: 1;
      white-space: nowrap;
    }
    .chev-row {
      display: flex;
      flex-direction: column;
      gap: 5px;
    }
    .chev {
      width: 32px;
      height: 32px;
      border-radius: 999px;
      border: none;
      background: linear-gradient(160deg, var(--scs-accent) 0%, var(--scs-accent-deep) 100%);
      color: #fff;
      box-shadow:
        0 2px 8px var(--scs-accent-glow),
        inset 0 1px 0 rgba(255,255,255,0.28);
      display: grid;
      place-items: center;
      cursor: pointer;
      transition: transform 0.16s ease, filter 0.16s ease, box-shadow 0.16s ease;
      padding: 0;
    }
    .chev:hover {
      filter: brightness(1.06);
      box-shadow:
        0 3px 12px var(--scs-accent-glow),
        inset 0 1px 0 rgba(255,255,255,0.32);
    }
    .chev:active, .chev.is-pressed {
      transform: scale(0.9);
      filter: brightness(0.96);
    }
    .chev svg { width: 15px; height: 15px; }

    .toolbar {
      display: grid;
      grid-template-columns: 1fr 1fr auto auto;
      gap: 8px;
      align-items: stretch;
    }
    .shortcuts {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(96px, 1fr));
      gap: 8px;
      align-items: stretch;
    }
    .shortcuts .pill {
      font-size: 0.78rem;
      min-height: 40px;
      padding: 0 12px;
    }
    @media (max-width: 420px) {
      .toolbar {
        grid-template-columns: 1fr 1fr;
      }
      .stop-btn, .rgb-panel { grid-column: span 1; }
      .zone.headrest { left: 50%; top: 12%; }
      .zone.lumbar { left: 48%; top: 40%; }
      .zone.full { left: 56%; top: 88%; }
      .zone.footrest { left: 82%; top: 58%; }
    }
    .pill, .stop-btn {
      border: 1px solid var(--scs-chip-border);
      border-radius: 999px;
      background: var(--scs-chip);
      color: var(--scs-ink);
      box-shadow: 0 1px 4px color-mix(in srgb, var(--scs-ink) 6%, transparent);
      min-height: 44px;
      cursor: pointer;
      transition: transform 0.15s ease, background 0.15s ease, box-shadow 0.15s ease;
      font: inherit;
      font-weight: 600;
      font-size: 0.84rem;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
      padding: 0 14px;
    }
    .pill:hover, .stop-btn:hover {
      box-shadow: 0 2px 8px color-mix(in srgb, var(--scs-ink) 10%, transparent);
    }
    .pill:active, .stop-btn:active, .pill.is-pressed, .stop-btn.is-pressed {
      transform: scale(0.96);
    }
    .pill:disabled {
      opacity: 0.45;
      cursor: not-allowed;
    }
    .pill svg, .stop-btn svg { width: 16px; height: 16px; opacity: 0.8; }
    .stop-btn {
      width: 44px;
      padding: 0;
      border-radius: 14px;
    }
    .rgb-panel {
      display: flex;
      align-items: center;
      gap: 7px;
      padding: 0 12px;
      border-radius: 999px;
      border: 1px solid var(--scs-chip-border);
      background: var(--scs-chip);
      box-shadow: 0 1px 4px color-mix(in srgb, var(--scs-ink) 6%, transparent);
      min-height: 44px;
    }
    .swatch {
      width: 18px;
      height: 18px;
      border-radius: 50%;
      border: 2px solid color-mix(in srgb, var(--scs-surface) 70%, white);
      box-shadow: 0 0 0 1px color-mix(in srgb, var(--scs-ink) 12%, transparent);
      cursor: pointer;
      padding: 0;
      transition: transform 0.15s ease;
    }
    .swatch:active { transform: scale(0.88); }
    .swatch.is-on {
      box-shadow: 0 0 0 2px var(--scs-accent);
    }
    .rgb-off {
      border: none;
      background: transparent;
      color: var(--scs-muted);
      font-size: 0.68rem;
      font-weight: 700;
      letter-spacing: 0.04em;
      cursor: pointer;
      padding: 4px;
    }
    .missing {
      font-size: 0.8rem;
      color: var(--scs-muted);
      text-align: center;
      padding: 8px;
    }
    .hidden { display: none !important; }
  `;

  function chevron(up) {
    return up
      ? `<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M7.4 15.4 12 10.8l4.6 4.6L18 14l-6-6-6 6z"/></svg>`
      : `<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M7.4 8.6 12 13.2l4.6-4.6L18 10l-6 6-6-6z"/></svg>`;
  }

  function brandIcon() {
    return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <path d="M4 14h16v3a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-3z"/>
      <path d="M6 14V9a2 2 0 0 1 2-2h5l5 4v3"/>
      <path d="M4 17v2M20 17v2"/>
    </svg>`;
  }

  function chairSvg() {
    return `
      <svg class="chair-svg" viewBox="0 0 380 280" role="img" aria-label="Leather recliner">
        <defs>
          <linearGradient id="leatherMain" x1="0.15" y1="0" x2="0.9" y2="1">
            <stop offset="0%" stop-color="#5c646e"/>
            <stop offset="28%" stop-color="#3d444d"/>
            <stop offset="62%" stop-color="#2a3038"/>
            <stop offset="100%" stop-color="#1a1e24"/>
          </linearGradient>
          <linearGradient id="leatherSide" x1="0" y1="0" x2="0.2" y2="1">
            <stop offset="0%" stop-color="#6a727c"/>
            <stop offset="45%" stop-color="#3a414a"/>
            <stop offset="100%" stop-color="#22272e"/>
          </linearGradient>
          <linearGradient id="leatherSoft" x1="0.2" y1="0" x2="0.8" y2="1">
            <stop offset="0%" stop-color="#4e5660"/>
            <stop offset="55%" stop-color="#30363e"/>
            <stop offset="100%" stop-color="#1e2329"/>
          </linearGradient>
          <linearGradient id="leatherHi" x1="0" y1="0" x2="1" y2="0.4">
            <stop offset="0%" stop-color="#7a828c" stop-opacity="0.55"/>
            <stop offset="100%" stop-color="#7a828c" stop-opacity="0"/>
          </linearGradient>
          <radialGradient id="seatGlow" cx="45%" cy="35%" r="65%">
            <stop offset="0%" stop-color="#6b7380" stop-opacity="0.35"/>
            <stop offset="100%" stop-color="#2a3038" stop-opacity="0"/>
          </radialGradient>
          <filter id="soft" x="-25%" y="-25%" width="150%" height="150%">
            <feDropShadow dx="0" dy="8" stdDeviation="6" flood-color="#000" flood-opacity="0.32"/>
          </filter>
          <filter id="glow" x="-40%" y="-40%" width="180%" height="180%">
            <feGaussianBlur stdDeviation="1.4" result="b"/>
            <feMerge>
              <feMergeNode in="b"/>
              <feMergeNode in="SourceGraphic"/>
            </feMerge>
          </filter>
        </defs>

        <!-- ambient floor light -->
        <ellipse cx="198" cy="248" rx="128" ry="14" fill="rgba(20,24,28,0.16)"/>

        <!-- chassis / base -->
        <g class="part full" data-part="full" filter="url(#soft)">
          <path d="M72 178c10-22 34-36 62-40l92-14c24-4 46 6 56 26l20 42c5 11-1 24-14 28H88c-16 0-24-16-16-42z" fill="url(#leatherSide)"/>
          <path d="M92 206h158c9 0 13 7 11 13l-5 14H96c-9 0-13-7-11-13z" fill="#15181c"/>
          <path d="M86 176c18-8 48-12 78-14" stroke="url(#leatherHi)" stroke-width="3" fill="none" stroke-linecap="round"/>
        </g>

        <!-- seat cushion -->
        <g class="part full" data-part="full">
          <path d="M102 156c20-10 54-16 96-18 34-2 64 4 82 18 9 7 8 18-3 24-30 18-86 24-138 15-24-4-42-18-37-39z" fill="url(#leatherMain)"/>
          <path d="M118 148c28-8 70-10 112-4" stroke="url(#leatherHi)" stroke-width="4" fill="none" stroke-linecap="round" opacity="0.55"/>
          <ellipse cx="168" cy="158" rx="58" ry="18" fill="url(#seatGlow)"/>
        </g>

        <!-- back / lumbar -->
        <g class="part lumbar" data-part="lumbar">
          <path d="M90 156c-8-40 2-86 30-114 9-9 22-7 28 2l36 56c9 13 4 30-10 38-28 18-62 24-78 14z" fill="url(#leatherSoft)"/>
          <path d="M112 74c12-5 22 1 27 12l20 36c5 9-1 18-11 20-17 5-32-1-38-14l-9-30c-2-11 4-20 11-24z" fill="#3a424c" opacity="0.5"/>
          <path d="M104 120c14-18 34-28 54-30" stroke="url(#leatherHi)" stroke-width="3" fill="none" stroke-linecap="round" opacity="0.4"/>
        </g>

        <!-- headrest -->
        <g class="part headrest" data-part="headrest">
          <path d="M112 58c-3-20 10-38 30-42 16-4 31 3 38 16l9 20c5 11-1 20-12 22-24 7-50 2-57-4-7-5-7-9-8-12z" fill="url(#leatherMain)"/>
          <path d="M124 44c10-12 28-14 40-5" stroke="#8a929c" stroke-width="2.5" fill="none" stroke-linecap="round" opacity="0.4"/>
          <path d="M120 52c16-2 34 0 46 8" stroke="url(#leatherHi)" stroke-width="3" fill="none" stroke-linecap="round" opacity="0.5"/>
        </g>

        <!-- arm -->
        <g class="part lumbar" data-part="lumbar">
          <path d="M78 132c-12 5-18 18-16 32 3 14 14 22 27 22h40c11 0 18-11 13-22-9-24-32-40-64-32z" fill="url(#leatherSide)"/>
          <path d="M82 148c14-8 34-10 50-4" stroke="url(#leatherHi)" stroke-width="2.5" fill="none" stroke-linecap="round" opacity="0.45"/>
        </g>

        <!-- footrest -->
        <g class="part footrest" data-part="footrest">
          <path d="M254 174c24 2 52 12 66 28 9 11 4 26-10 30-28 9-68 4-92-10-11-7-10-20 1-26 12-9 24-18 35-22z" fill="url(#leatherMain)"/>
          <path d="M268 194c18 5 38 12 50 20" stroke="#7a828c" stroke-width="2.5" fill="none" stroke-linecap="round" opacity="0.35"/>
          <path d="M258 182c16 2 36 8 50 16" stroke="url(#leatherHi)" stroke-width="3" fill="none" stroke-linecap="round" opacity="0.4"/>
        </g>

        <!-- contour hotspots (follow leather geometry — not schematic boxes) -->
        <g filter="url(#glow)">
          <path class="hotspot" data-zone="headrest" tabindex="0" role="button" aria-label="Headrest"
            d="M112 58c-3-20 10-38 30-42 16-4 31 3 38 16l9 20c5 11-1 20-12 22-24 7-50 2-57-4-7-5-7-9-8-12z"/>
          <path class="hotspot" data-zone="lumbar" tabindex="0" role="button" aria-label="Lumbar"
            d="M90 156c-8-40 2-86 30-114 9-9 22-7 28 2l36 56c9 13 4 30-10 38-28 18-62 24-78 14z"/>
          <path class="hotspot" data-zone="full" tabindex="0" role="button" aria-label="Full seat"
            d="M102 156c20-10 54-16 96-18 34-2 64 4 82 18 9 7 8 18-3 24-30 18-86 24-138 15-24-4-42-18-37-39z"/>
          <path class="hotspot" data-zone="footrest" tabindex="0" role="button" aria-label="Footrest"
            d="M254 174c24 2 52 12 66 28 9 11 4 26-10 30-28 9-68 4-92-10-11-7-10-20 1-26 12-9 24-18 35-22z"/>
        </g>
      </svg>
    `;
  }

  class ScsPoltroneChairCard extends HTMLElement {
    static getStubConfig() {
      return {
        name: "",
        device_id: "",
        entities: {},
      };
    }

    static getConfigElement() {
      return document.createElement(EDITOR_TYPE);
    }

    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      this._config = {};
      this._busy = {};
      this._animTimers = {};
      this._registry = null;
      this._registryPromise = null;
      this._lastStructure = null;
      this._onClick = (ev) => this._handleClick(ev);
      this._onKeyDown = (ev) => this._handleKeyDown(ev);
    }

    setConfig(config) {
      if (!config) throw new Error("Invalid configuration");
      this._config = {
        name: config.name || "",
        device_id: config.device_id || "",
        entities: { ...(config.entities || {}) },
      };
      // Allow top-level entity shortcuts in YAML
      for (const key of ENTITY_KEYS) {
        if (config[key] && !this._config.entities[key]) {
          this._config.entities[key] = config[key];
        }
      }
      this._lastStructure = null;
      this._render();
    }

    set hass(hass) {
      this._hass = hass;
      this._ensureRegistry();
      if (!this.shadowRoot?.querySelector("ha-card")) {
        this._render();
        return;
      }
      const entities = this._entities();
      const signature = entityStructureSignature(entities);
      if (signature !== this._lastStructure) {
        this._render();
        return;
      }
      // Avoid full DOM rebuild on every HA state tick — that was canceling
      // clicks mid-press (open/close, Memory, Stop, RGB looked "dead").
      this._patchDynamic(entities);
    }

    get hass() {
      return this._hass;
    }

    getCardSize() {
      return 7;
    }

    connectedCallback() {
      if (this.shadowRoot && !this._delegated) {
        this.shadowRoot.addEventListener("click", this._onClick);
        this.shadowRoot.addEventListener("keydown", this._onKeyDown);
        this._delegated = true;
      }
      this._ensureRegistry();
      this._render();
    }

    disconnectedCallback() {
      Object.values(this._animTimers).forEach((id) => clearTimeout(id));
      this._animTimers = {};
    }

    _ensureRegistry() {
      if (!this._hass?.callWS || this._registry || this._registryPromise) return;
      this._registryPromise = this._hass
        .callWS({ type: "config/entity_registry/list" })
        .then((list) => {
          this._registry = Array.isArray(list) ? list : [];
          this._registryPromise = null;
          this._lastStructure = null;
          this._render();
        })
        .catch((err) => {
          console.warn("SCS Poltrone chair card: entity registry list failed", err);
          this._registry = [];
          this._registryPromise = null;
        });
    }

    _entities() {
      return resolveEntities(this._hass, this._config, this._registry);
    }

    _call(domain, service, entityId, data = {}) {
      if (!this._hass || !entityId) return Promise.resolve();
      // Modern HA expects the entity in `target` (4th arg). Passing entity_id
      // only inside service_data can no-op on target-required services.
      const serviceData = { ...data };
      return this._hass
        .callService(domain, service, serviceData, { entity_id: entityId })
        .catch((err) => {
          console.error(
            "SCS Poltrone chair card: service call failed",
            `${domain}.${service}`,
            entityId,
            err
          );
        });
    }

    _flashPart(part, direction) {
      const root = this.shadowRoot;
      if (!root) return;
      root.querySelectorAll(`.part.${part}`).forEach((el) => {
        el.classList.remove("is-open", "is-close", "is-active");
        // force reflow for restart
        void el.offsetWidth;
        el.classList.add("is-active", direction === "open" ? "is-open" : "is-close");
      });
      root.querySelectorAll(`.hotspot[data-zone="${part === "full" ? "full" : part}"]`).forEach((el) => {
        el.classList.add("is-busy");
      });
      clearTimeout(this._animTimers[part]);
      this._animTimers[part] = setTimeout(() => {
        root.querySelectorAll(`.part.${part}`).forEach((el) => {
          el.classList.remove("is-open", "is-close", "is-active");
        });
        root.querySelectorAll(".hotspot.is-busy").forEach((el) => el.classList.remove("is-busy"));
      }, 700);
    }

    _move(zone, direction) {
      const entities = this._entities();
      const map = {
        headrest: entities.cover_headrest,
        lumbar: entities.cover_lumbar,
        footrest: entities.cover_footrest,
        full: entities.cover_all,
      };
      const entityId = map[zone];
      if (!entityId) return;
      this._flashPart(zone === "full" ? "full" : zone, direction);
      this._call("cover", direction === "open" ? "open_cover" : "close_cover", entityId);
    }

    _stopAll() {
      const entities = this._entities();
      // One STOP on the chair is enough; prefer the All cover, else any motor.
      const target =
        entities.cover_all ||
        entities.cover_footrest ||
        entities.cover_headrest ||
        entities.cover_lumbar;
      if (target) this._call("cover", "stop_cover", target);
    }

    _memory(which) {
      const entities = this._entities();
      const id = which === 1 ? entities.memory_1 : entities.memory_2;
      if (!id) return;
      this._call("button", "press", id);
    }

    _shortcut(entityId) {
      if (!entityId) return;
      this._call("button", "press", entityId);
    }

    _setRgb(rgb) {
      const entities = this._entities();
      if (!entities.light) return;
      this._call("light", "turn_on", entities.light, {
        rgb_color: rgb,
        brightness: 180,
      });
    }

    _rgbOff() {
      const entities = this._entities();
      if (!entities.light) return;
      this._call("light", "turn_off", entities.light);
    }

    _shortcutEntries(entities) {
      return SHORTCUT_SLOTS.map((slot) => {
        const entityId = entities[`shortcut_${slot}`];
        if (!entityId) return null;
        return { slot, entityId, label: this._shortcutLabel(entityId) };
      }).filter(Boolean);
    }

    _shortcutLabel(entityId) {
      const state = this._hass?.states?.[entityId];
      let name = state?.attributes?.friendly_name || entityId.split(".").pop() || entityId;
      const candidates = [];
      if (this._config.name) candidates.push(this._config.name);
      const device = this._hass?.devices?.[this._config.device_id];
      if (device?.name_by_user) candidates.push(device.name_by_user);
      if (device?.name) candidates.push(device.name);
      for (const title of candidates) {
        if (!title) continue;
        const prefix = new RegExp(
          `^${title.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}[\\s\\-_]+`,
          "i"
        );
        if (prefix.test(name)) {
          name = name.replace(prefix, "");
          break;
        }
      }
      return name || "Shortcut";
    }

    _handleClick(ev) {
      const actionEl = ev.target.closest?.("[data-action]");
      if (actionEl && this.shadowRoot.contains(actionEl)) {
        ev.preventDefault();
        ev.stopPropagation();
        actionEl.classList.add("is-pressed");
        setTimeout(() => actionEl.classList.remove("is-pressed"), 160);
        const action = actionEl.getAttribute("data-action");
        if (action === "move") {
          this._move(actionEl.getAttribute("data-zone"), actionEl.getAttribute("data-dir"));
        } else if (action === "stop") {
          this._stopAll();
        } else if (action === "memory") {
          this._memory(Number(actionEl.getAttribute("data-memory")));
        } else if (action === "shortcut") {
          this._shortcut(actionEl.getAttribute("data-entity"));
        } else if (action === "rgb") {
          const rgb = actionEl.getAttribute("data-rgb").split(",").map(Number);
          this._setRgb(rgb);
        } else if (action === "rgb-off") {
          this._rgbOff();
        }
        return;
      }

      const hotspot = ev.target.closest?.(".hotspot");
      if (hotspot && this.shadowRoot.contains(hotspot)) {
        ev.preventDefault();
        this._move(hotspot.getAttribute("data-zone"), "open");
      }
    }

    _handleKeyDown(ev) {
      const hotspot = ev.target.closest?.(".hotspot");
      if (!hotspot || !this.shadowRoot.contains(hotspot)) return;
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        this._move(hotspot.getAttribute("data-zone"), "open");
      }
    }

    _patchDynamic(entities) {
      const root = this.shadowRoot;
      if (!root) return;
      const titleEl = root.querySelector(".title");
      if (titleEl) {
        titleEl.textContent = deviceTitle(this._hass, this._config, entities);
      }

      const lightState = entities.light && this._hass?.states?.[entities.light];
      const lightOn = lightState && lightState.state === "on";
      const currentRgb = lightState?.attributes?.rgb_color;
      root.querySelectorAll(".swatch[data-rgb]").forEach((el) => {
        const rgb = el.getAttribute("data-rgb").split(",").map(Number);
        const active =
          lightOn &&
          currentRgb &&
          currentRgb[0] === rgb[0] &&
          currentRgb[1] === rgb[1] &&
          currentRgb[2] === rgb[2];
        el.classList.toggle("is-on", Boolean(active));
      });

      root.querySelectorAll("[data-action='shortcut']").forEach((el) => {
        const entityId = el.getAttribute("data-entity");
        if (!entityId) return;
        const label = this._shortcutLabel(entityId);
        if (el.textContent.trim() !== label) el.textContent = label;
      });
    }

    _render() {
      if (!this.shadowRoot) return;
      const entities = this._entities();
      this._lastStructure = entityStructureSignature(entities);
      const title = deviceTitle(this._hass, this._config, entities);
      const shortcuts = this._shortcutEntries(entities);
      const hasAny =
        entities.cover_all ||
        entities.cover_headrest ||
        entities.cover_lumbar ||
        entities.cover_footrest ||
        entities.memory_1 ||
        entities.memory_2 ||
        shortcuts.length;
      const lightState = entities.light && this._hass?.states?.[entities.light];
      const lightOn = lightState && lightState.state === "on";
      const currentRgb = lightState?.attributes?.rgb_color;

      this.shadowRoot.innerHTML = `
        <style>${CARD_STYLES}</style>
        <ha-card>
          <div class="wrap">
            <div class="brand-row">
              <div class="brand-mark">${brandIcon()}</div>
              <div class="brand-copy">
                <div class="brand">SCS Poltrone</div>
                <div class="title">${this._escape(title)}</div>
              </div>
            </div>

            ${
              hasAny
                ? `<div class="stage">
                    ${chairSvg()}
                    <div class="controls-layer">
                      ${this._zoneControls("headrest", "Headrest", !!entities.cover_headrest)}
                      ${this._zoneControls("lumbar", "Lumbar", !!entities.cover_lumbar)}
                      ${this._zoneControls("full", "Full seat", !!entities.cover_all)}
                      ${this._zoneControls("footrest", "Footrest", !!entities.cover_footrest)}
                    </div>
                  </div>
                  <div class="toolbar">
                    <button type="button" class="pill" data-action="memory" data-memory="1" ${entities.memory_1 ? "" : "disabled"}>
                      <svg viewBox="0 0 24 24"><path fill="currentColor" d="M6 4h9a2 2 0 0 1 2 2v14l-6.5-3L4 20V6a2 2 0 0 1 2-2z"/></svg>
                      Memory 1
                    </button>
                    <button type="button" class="pill" data-action="memory" data-memory="2" ${entities.memory_2 ? "" : "disabled"}>
                      <svg viewBox="0 0 24 24"><path fill="currentColor" d="M6 4h9a2 2 0 0 1 2 2v14l-6.5-3L4 20V6a2 2 0 0 1 2-2z"/></svg>
                      Memory 2
                    </button>
                    <button type="button" class="stop-btn" data-action="stop" title="Stop" aria-label="Stop">
                      <svg viewBox="0 0 24 24"><rect x="6" y="6" width="12" height="12" rx="1.5" fill="currentColor"/></svg>
                    </button>
                    ${
                      entities.light
                        ? `<div class="rgb-panel" title="RGB">
                            ${RGB_PRESETS.map((p) => {
                              const active =
                                lightOn &&
                                currentRgb &&
                                currentRgb[0] === p.rgb[0] &&
                                currentRgb[1] === p.rgb[1] &&
                                currentRgb[2] === p.rgb[2];
                              return `<button type="button" class="swatch${active ? " is-on" : ""}" data-action="rgb" data-rgb="${p.rgb.join(",")}" style="background:rgb(${p.rgb.join(",")})" title="${p.name}" aria-label="${p.name}"></button>`;
                            }).join("")}
                            <button type="button" class="rgb-off" data-action="rgb-off" title="Lights off">OFF</button>
                          </div>`
                        : `<div class="rgb-panel hidden"></div>`
                    }
                  </div>
                  ${
                    shortcuts.length
                      ? `<div class="shortcuts" role="group" aria-label="Shared shortcuts">
                          ${shortcuts
                            .map(
                              (item) =>
                                `<button type="button" class="pill" data-action="shortcut" data-entity="${this._escape(item.entityId)}" title="${this._escape(item.label)}">${this._escape(item.label)}</button>`
                            )
                            .join("")}
                        </div>`
                      : ""
                  }`
                : `<div class="missing">Pick a SCS Poltrone device (or map entities) in the card editor.</div>`
            }
          </div>
        </ha-card>
      `;
    }

    _zoneControls(zone, label, enabled) {
      if (!enabled) return "";
      return `
        <div class="zone ${zone}">
          <div class="zone-label">${label}</div>
          <div class="chev-row">
            <button type="button" class="chev" data-action="move" data-zone="${zone}" data-dir="open" title="${label} open" aria-label="${label} open">${chevron(true)}</button>
            <button type="button" class="chev" data-action="move" data-zone="${zone}" data-dir="close" title="${label} close" aria-label="${label} close">${chevron(false)}</button>
          </div>
        </div>
      `;
    }

    _escape(text) {
      return String(text)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }
  }

  const EDITOR_STYLES = `
    .editor {
      display: grid;
      gap: 12px;
      padding: 4px 0 8px;
    }
    .hint {
      color: var(--secondary-text-color);
      font-size: 0.85rem;
      line-height: 1.35;
    }
    .row { display: grid; gap: 4px; }
    label {
      font-size: 0.8rem;
      font-weight: 600;
      color: var(--primary-text-color);
    }
    input, select {
      width: 100%;
      box-sizing: border-box;
      border-radius: 8px;
      border: 1px solid var(--divider-color);
      background: var(--card-background-color);
      color: var(--primary-text-color);
      padding: 8px 10px;
      font: inherit;
    }
    .grid {
      display: grid;
      gap: 10px;
    }
  `;

  class ScsPoltroneChairCardEditor extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      this._config = {};
    }

    setConfig(config) {
      this._config = {
        name: config.name || "",
        device_id: config.device_id || "",
        entities: { ...(config.entities || {}) },
      };
      for (const key of ENTITY_KEYS) {
        if (config[key] && !this._config.entities[key]) {
          this._config.entities[key] = config[key];
        }
      }
      this._render();
    }

    set hass(hass) {
      this._hass = hass;
      this._render();
    }

    _devices() {
      if (!this._hass?.devices) return [];
      return Object.values(this._hass.devices)
        .filter((d) => {
          const ids = d.identifiers || [];
          return ids.some((pair) => Array.isArray(pair) && pair[0] === DOMAIN);
        })
        .sort((a, b) =>
          (a.name_by_user || a.name || "").localeCompare(b.name_by_user || b.name || "")
        );
    }

    _entitiesForDomain(domain) {
      if (!this._hass?.states) return [];
      return Object.keys(this._hass.states)
        .filter((id) => id.startsWith(`${domain}.`))
        .sort();
    }

    _update(patch, entityPatch) {
      const next = {
        ...this._config,
        ...patch,
        entities: { ...this._config.entities, ...(entityPatch || {}) },
      };
      // Drop empty optional fields
      if (!next.name) delete next.name;
      if (!next.device_id) delete next.device_id;
      Object.keys(next.entities).forEach((k) => {
        if (!next.entities[k]) delete next.entities[k];
      });
      if (!Object.keys(next.entities).length) delete next.entities;
      this._config = {
        name: next.name || "",
        device_id: next.device_id || "",
        entities: { ...(next.entities || {}) },
      };
      fireEvent(this, "config-changed", { config: { type: `custom:${CARD_TYPE}`, ...next } });
      this._render();
    }

    _onDeviceChange(deviceId) {
      const entities = {};
      if (deviceId && this._hass) {
        Object.assign(entities, resolveEntities(this._hass, { device_id: deviceId, entities: {} }));
      }
      this._update({ device_id: deviceId }, entities);
    }

    _render() {
      if (!this.shadowRoot) return;
      const devices = this._devices();
      const covers = this._entitiesForDomain("cover");
      const buttons = this._entitiesForDomain("button");
      const lights = this._entitiesForDomain("light");
      const ents = this._config.entities || {};

      const options = (list, current, allowEmpty = true) => {
        const opts = allowEmpty ? [`<option value="">—</option>`] : [];
        for (const id of list) {
          const selected = id === current ? "selected" : "";
          opts.push(`<option value="${id}" ${selected}>${id}</option>`);
        }
        return opts.join("");
      };

      this.shadowRoot.innerHTML = `
        <style>${EDITOR_STYLES}</style>
        <div class="editor">
          <div class="hint">
            Prefer picking a SCS Poltrone device — covers, memory, shared shortcuts, and RGB (when linked) are mapped automatically. Override individual entities below if needed. Shortcuts appear as a second toolbar row under Memory.
          </div>
          <div class="row">
            <label for="name">Title (optional)</label>
            <input id="name" type="text" value="${this._escapeAttr(this._config.name || "")}" placeholder="Uses device name when empty" />
          </div>
          <div class="row">
            <label for="device">Device</label>
            <select id="device">
              <option value="">— select device —</option>
              ${devices
                .map((d) => {
                  const label = d.name_by_user || d.name || d.id;
                  const selected = d.id === this._config.device_id ? "selected" : "";
                  return `<option value="${d.id}" ${selected}>${this._escapeAttr(label)}</option>`;
                })
                .join("")}
            </select>
          </div>
          <div class="grid">
            <div class="row"><label>Cover · All</label><select data-ent="cover_all">${options(covers, ents.cover_all)}</select></div>
            <div class="row"><label>Cover · Headrest</label><select data-ent="cover_headrest">${options(covers, ents.cover_headrest)}</select></div>
            <div class="row"><label>Cover · Lumbar</label><select data-ent="cover_lumbar">${options(covers, ents.cover_lumbar)}</select></div>
            <div class="row"><label>Cover · Footrest</label><select data-ent="cover_footrest">${options(covers, ents.cover_footrest)}</select></div>
            <div class="row"><label>Memory 1</label><select data-ent="memory_1">${options(buttons, ents.memory_1)}</select></div>
            <div class="row"><label>Memory 2</label><select data-ent="memory_2">${options(buttons, ents.memory_2)}</select></div>
            <div class="row"><label>Shortcut 1</label><select data-ent="shortcut_1">${options(buttons, ents.shortcut_1)}</select></div>
            <div class="row"><label>Shortcut 2</label><select data-ent="shortcut_2">${options(buttons, ents.shortcut_2)}</select></div>
            <div class="row"><label>Shortcut 3</label><select data-ent="shortcut_3">${options(buttons, ents.shortcut_3)}</select></div>
            <div class="row"><label>Shortcut 4</label><select data-ent="shortcut_4">${options(buttons, ents.shortcut_4)}</select></div>
            <div class="row"><label>RGB light (optional)</label><select data-ent="light">${options(lights, ents.light)}</select></div>
          </div>
        </div>
      `;

      this.shadowRoot.getElementById("name").addEventListener("change", (ev) => {
        this._update({ name: ev.target.value.trim() });
      });
      this.shadowRoot.getElementById("device").addEventListener("change", (ev) => {
        this._onDeviceChange(ev.target.value);
      });
      this.shadowRoot.querySelectorAll("select[data-ent]").forEach((sel) => {
        sel.addEventListener("change", (ev) => {
          const key = ev.target.getAttribute("data-ent");
          this._update({}, { [key]: ev.target.value });
        });
      });
    }

    _escapeAttr(text) {
      return String(text)
        .replace(/&/g, "&amp;")
        .replace(/"/g, "&quot;")
        .replace(/</g, "&lt;");
    }
  }

  /**
   * Define into the current customElements registry, then self-heal if HA's
   * 2026.8+ scoped-registry polyfill later swaps window.customElements
   * (frontend#52960 / lovelace-multiple-entity-row defineElement pattern).
   *
   * Prefer loading this file ONLY as a Lovelace `type: module` Dashboard
   * Resource — the app imports those after the polyfill. Avoid
   * add_extra_js_url / extra_module_url, which race the swap.
   */
  const POLL_INTERVAL_MS = 1000;
  const POLL_ROUNDS = 30;
  const registryAtLoad = customElements;
  const pending = new Map();
  let rounds = 0;
  let watching = false;

  function checkRegistry(via) {
    try {
      // Identity is the signal: until customElements is swapped there is
      // nothing to conclude — keep watching.
      if (customElements === registryAtLoad) return;
      const healed = [];
      for (const [name, ctor] of pending) {
        if (customElements.get(name)) {
          pending.delete(name);
          continue;
        }
        try {
          // Same constructor — polyfill accepts a post-swap re-define of a
          // tag that already landed in the native registry (verified on 2026.8).
          customElements.define(name, ctor);
          healed.push(name);
          pending.delete(name);
        } catch (err) {
          console.warn(
            `SCS Poltrone chair card: re-defining ${name} after registry swap failed`,
            err
          );
        }
      }
      if (healed.length) {
        console.info(
          `SCS Poltrone chair card: re-defined ${healed.join(", ")} after ` +
            `customElements registry swap, caught by ${via} (frontend#52960)`
        );
      }
    } catch (err) {
      console.warn("SCS Poltrone chair card: customElements registry check failed", err);
    }
  }

  function pollRegistry() {
    if (!pending.size) return;
    if (rounds >= POLL_ROUNDS) {
      pending.clear();
      return;
    }
    rounds += 1;
    window.setTimeout(() => {
      checkRegistry("fallback poll");
      pollRegistry();
    }, POLL_INTERVAL_MS);
  }

  function watchRegistry() {
    if (watching) return;
    watching = true;
    try {
      registryAtLoad
        .whenDefined("home-assistant")
        .then(() => checkRegistry("ha-boot signal"))
        .catch(() => undefined);
    } catch (_err) {
      // Non-HA hosts — poll alone is enough.
    }
    pollRegistry();
  }

  function defineElement(name, ctor) {
    try {
      if (registryAtLoad.get(name)) {
        console.warn(
          `SCS Poltrone chair card: ${name} is already defined — a duplicate ` +
            `resource entry or stale cached copy loaded first`
        );
        return;
      }
      registryAtLoad.define(name, ctor);
    } catch (err) {
      console.warn(`SCS Poltrone chair card: defining ${name} failed`, err);
      return;
    }
    pending.set(name, ctor);
    watchRegistry();
  }

  defineElement(CARD_TYPE, ScsPoltroneChairCard);
  defineElement(EDITOR_TYPE, ScsPoltroneChairCardEditor);

  window.customCards = window.customCards || [];
  if (!window.customCards.some((c) => c.type === CARD_TYPE)) {
    window.customCards.push({
      type: CARD_TYPE,
      name: "SCS Poltrone Chair",
      description: "Interactive recliner diagram for SCS Poltrone covers, memory, shared shortcuts, and RGB.",
      preview: true,
      documentationURL: "https://github.com/richx83-ux/scs-poltrone",
    });
  }

  console.info(
    `%c SCS-POLTRONE-CHAIR-CARD %c ${CARD_VERSION} registered `,
    "background:#2bb8a8;color:#fff;font-weight:700",
    "background:transparent;color:#2bb8a8;font-weight:700"
  );
})();
