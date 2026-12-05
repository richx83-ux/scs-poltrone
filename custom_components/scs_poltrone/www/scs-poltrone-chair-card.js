/**
 * SCS Poltrone interactive chair Lovelace card.
 * Bundled with the scs_poltrone integration — no separate HACS frontend install.
 */
(() => {
  const CARD_VERSION = "0.8.3";
  const CARD_TYPE = "scs-poltrone-chair-card";
  const EDITOR_TYPE = "scs-poltrone-chair-card-editor";
  const DOMAIN = "scs_poltrone";

  const ENTITY_KEYS = [
    "cover_all",
    "cover_headrest",
    "cover_lumbar",
    "cover_footrest",
    "memory_1",
    "memory_2",
    "light",
  ];

  const UNIQUE_SUFFIX = {
    cover_all: "_all",
    cover_headrest: "_headrest",
    cover_lumbar: "_lumbar",
    cover_footrest: "_footrest",
    memory_1: "_memory_1",
    memory_2: "_memory_2",
    light: "_rgb",
  };

  const ENTITY_ID_HINT = {
    cover_all: ["_all", ".all"],
    cover_headrest: ["headrest"],
    cover_lumbar: ["lumbar"],
    cover_footrest: ["footrest"],
    memory_1: ["memory_1", "memory-1"],
    memory_2: ["memory_2", "memory-2"],
    light: ["_rgb", ".rgb"],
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

  function resolveEntities(hass, config) {
    const mapped = { ...(config.entities || {}) };
    const deviceId = config.device_id;
    if (!hass || !deviceId || !hass.entities) {
      return mapped;
    }

    const deviceEntities = Object.values(hass.entities).filter(
      (entry) => entry && entry.device_id === deviceId
    );

    for (const key of ENTITY_KEYS) {
      if (mapped[key]) continue;
      const suffix = UNIQUE_SUFFIX[key];
      const hints = ENTITY_ID_HINT[key] || [];
      const match = deviceEntities.find((entry) => {
        const uid = (entry.unique_id || "").toLowerCase();
        const eid = (entry.entity_id || "").toLowerCase();
        if (suffix && uid.endsWith(suffix)) return true;
        return hints.some((hint) => eid.includes(hint));
      });
      if (match) mapped[key] = match.entity_id;
    }
    return mapped;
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
      --scs-accent-soft: rgba(43, 184, 168, 0.22);
      --scs-ink: var(--primary-text-color, #1c1f24);
      --scs-muted: var(--secondary-text-color, #6b7280);
      --scs-surface: var(--ha-card-background, var(--card-background-color, #eef0f3));
      --scs-panel: color-mix(in srgb, var(--scs-surface) 88%, white);
      --scs-leather: #2a2e34;
      --scs-leather-mid: #3a4048;
      --scs-leather-hi: #505860;
      display: block;
    }
    ha-card {
      background: linear-gradient(165deg, #f3f4f6 0%, #e8eaee 55%, #dde1e7 100%);
      border-radius: var(--ha-card-border-radius, 16px);
      overflow: hidden;
      box-shadow: var(--ha-card-box-shadow, 0 8px 28px rgba(28, 31, 36, 0.08));
      color: var(--scs-ink);
      font-family: "Segoe UI", "Helvetica Neue", system-ui, sans-serif;
    }
    @media (prefers-color-scheme: dark) {
      ha-card {
        background: linear-gradient(165deg, #2a2d33 0%, #23262c 55%, #1c1f24 100%);
      }
    }
    .wrap {
      padding: 16px 16px 14px;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    .brand-row {
      display: flex;
      align-items: center;
      gap: 10px;
    }
    .brand-mark {
      width: 28px;
      height: 28px;
      border-radius: 8px;
      background: color-mix(in srgb, var(--scs-accent) 18%, transparent);
      color: var(--scs-accent);
      display: grid;
      place-items: center;
      flex-shrink: 0;
    }
    .brand-mark svg { width: 18px; height: 18px; }
    .brand-copy { min-width: 0; }
    .brand {
      font-size: 0.72rem;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--scs-muted);
      font-weight: 600;
    }
    .title {
      font-size: 1.45rem;
      font-weight: 700;
      line-height: 1.15;
      margin: 2px 0 0;
      border-bottom: 1px solid color-mix(in srgb, var(--scs-ink) 12%, transparent);
      padding-bottom: 8px;
    }
    .stage {
      position: relative;
      border-radius: 14px;
      background:
        radial-gradient(ellipse at 50% 80%, rgba(43, 184, 168, 0.08), transparent 55%),
        linear-gradient(180deg, rgba(255,255,255,0.35), rgba(255,255,255,0.05));
      padding: 8px 4px 4px;
      min-height: 250px;
    }
    .chair-svg {
      width: 100%;
      height: auto;
      display: block;
      max-height: 280px;
    }
    .part {
      transform-box: fill-box;
      transform-origin: center;
      transition: transform 0.35s cubic-bezier(0.22, 1, 0.36, 1), filter 0.25s ease;
    }
    .part.is-active {
      filter: drop-shadow(0 0 6px rgba(43, 184, 168, 0.55));
    }
    .part.headrest.is-open { transform: translateY(-4px) rotate(-2deg); }
    .part.headrest.is-close { transform: translateY(3px) rotate(1.5deg); }
    .part.lumbar.is-open { transform: translateX(3px) scaleX(1.03); }
    .part.lumbar.is-close { transform: translateX(-2px) scaleX(0.98); }
    .part.footrest.is-open { transform: translate(6px, -2px) rotate(-3deg); }
    .part.footrest.is-close { transform: translate(-4px, 3px) rotate(2deg); }
    .part.full.is-open { transform: translateY(-3px) rotate(-1.5deg); }
    .part.full.is-close { transform: translateY(2px) rotate(1deg); }

    .hotspot {
      fill: transparent;
      stroke: var(--scs-accent);
      stroke-width: 2.2;
      stroke-linejoin: round;
      opacity: 0.85;
      cursor: pointer;
      transition: opacity 0.2s ease, stroke-width 0.2s ease;
    }
    .hotspot:hover, .hotspot:focus {
      opacity: 1;
      stroke-width: 2.8;
      outline: none;
    }
    .hotspot.is-busy {
      animation: pulse-stroke 0.9s ease-in-out 2;
    }
    @keyframes pulse-stroke {
      0%, 100% { opacity: 0.75; }
      50% { opacity: 1; stroke-width: 3.2; }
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
      gap: 4px;
      pointer-events: auto;
      transform: translate(-50%, -50%);
    }
    .zone.headrest { left: 34%; top: 18%; }
    .zone.lumbar { left: 28%; top: 48%; }
    .zone.full { left: 48%; top: 62%; }
    .zone.footrest { left: 78%; top: 58%; }

    .chev-row {
      display: flex;
      gap: 4px;
    }
    .chev {
      width: 30px;
      height: 30px;
      border-radius: 999px;
      border: none;
      background: rgba(255, 255, 255, 0.92);
      color: #1c1f24;
      box-shadow: 0 2px 8px rgba(28, 31, 36, 0.16);
      display: grid;
      place-items: center;
      cursor: pointer;
      transition: transform 0.15s ease, background 0.15s ease;
      padding: 0;
    }
    .chev:hover { background: #fff; }
    .chev:active, .chev.is-pressed {
      transform: scale(0.9);
      background: color-mix(in srgb, var(--scs-accent) 22%, white);
    }
    .chev svg { width: 14px; height: 14px; }
    .zone-label {
      font-size: 0.62rem;
      font-weight: 700;
      letter-spacing: 0.08em;
      color: var(--scs-muted);
      text-transform: uppercase;
      text-shadow: 0 1px 0 rgba(255,255,255,0.35);
    }

    .toolbar {
      display: grid;
      grid-template-columns: 1fr 1fr auto auto;
      gap: 8px;
      align-items: stretch;
    }
    @media (max-width: 420px) {
      .toolbar {
        grid-template-columns: 1fr 1fr;
      }
      .stop-btn, .rgb-panel { grid-column: span 1; }
    }
    .pill, .stop-btn {
      border: none;
      border-radius: 999px;
      background: rgba(255, 255, 255, 0.92);
      color: var(--scs-ink);
      box-shadow: 0 2px 10px rgba(28, 31, 36, 0.1);
      min-height: 42px;
      cursor: pointer;
      transition: transform 0.15s ease, background 0.15s ease;
      font: inherit;
      font-weight: 600;
      font-size: 0.85rem;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
      padding: 0 14px;
    }
    .pill:active, .stop-btn:active, .pill.is-pressed, .stop-btn.is-pressed {
      transform: scale(0.96);
    }
    .pill svg, .stop-btn svg { width: 16px; height: 16px; opacity: 0.85; }
    .stop-btn {
      width: 42px;
      padding: 0;
      border-radius: 12px;
    }
    .rgb-panel {
      display: flex;
      align-items: center;
      gap: 6px;
      padding: 0 10px;
      border-radius: 999px;
      background: rgba(255, 255, 255, 0.92);
      box-shadow: 0 2px 10px rgba(28, 31, 36, 0.1);
      min-height: 42px;
    }
    .swatch {
      width: 18px;
      height: 18px;
      border-radius: 50%;
      border: 2px solid rgba(255,255,255,0.9);
      box-shadow: 0 0 0 1px rgba(28,31,36,0.12);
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
      font-size: 0.7rem;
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
      <svg class="chair-svg" viewBox="0 0 360 260" role="img" aria-label="Recliner diagram">
        <defs>
          <linearGradient id="leather" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="#4a515a"/>
            <stop offset="45%" stop-color="#2f343b"/>
            <stop offset="100%" stop-color="#1f2328"/>
          </linearGradient>
          <linearGradient id="leatherSide" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#5a616a"/>
            <stop offset="100%" stop-color="#2a2f35"/>
          </linearGradient>
          <filter id="soft" x="-20%" y="-20%" width="140%" height="140%">
            <feDropShadow dx="0" dy="6" stdDeviation="5" flood-color="#000" flood-opacity="0.28"/>
          </filter>
        </defs>

        <!-- floor shadow -->
        <ellipse cx="190" cy="236" rx="118" ry="12" fill="rgba(28,31,36,0.14)"/>

        <!-- base / chassis -->
        <g class="part full" data-part="full" filter="url(#soft)">
          <path d="M78 168c8-18 28-30 52-34l86-12c22-3 42 8 50 26l18 40c4 10-2 22-14 26H92c-14 0-22-14-14-28z" fill="url(#leatherSide)"/>
          <path d="M96 196h150c8 0 12 6 10 12l-4 12H98c-8 0-12-6-10-12z" fill="#1a1d21"/>
        </g>

        <!-- seat cushion -->
        <g class="part full" data-part="full">
          <path d="M108 148c18-8 48-14 86-16 30-2 58 4 74 16 8 6 8 16-2 22-28 16-78 22-126 14-22-4-38-16-32-36z" fill="url(#leather)"/>
        </g>

        <!-- back / lumbar -->
        <g class="part lumbar" data-part="lumbar">
          <path d="M96 148c-6-36 4-78 28-104 8-8 20-6 26 2l34 52c8 12 4 28-8 36-26 16-58 22-74 14z" fill="url(#leather)"/>
          <path d="M118 70c10-4 20 2 24 12l18 34c4 8-2 16-10 18-16 4-30-2-36-14l-8-28c-2-10 4-18 12-22z" fill="#3d444d" opacity="0.55"/>
        </g>

        <!-- headrest -->
        <g class="part headrest" data-part="headrest">
          <path d="M118 54c-2-18 10-34 28-38 14-3 28 4 34 16l8 18c4 10-2 18-12 20-22 6-46 2-52-4-6-4-6-8-6-12z" fill="url(#leather)"/>
          <path d="M128 42c8-10 24-12 34-4" stroke="#6a727c" stroke-width="3" fill="none" stroke-linecap="round" opacity="0.45"/>
        </g>

        <!-- arm -->
        <g class="part lumbar" data-part="lumbar">
          <path d="M86 126c-10 4-16 16-14 28 2 12 12 20 24 20h36c10 0 16-10 12-20-8-22-28-36-58-28z" fill="url(#leatherSide)"/>
        </g>

        <!-- footrest -->
        <g class="part footrest" data-part="footrest">
          <path d="M248 168c22 2 46 10 58 24 8 10 4 24-8 28-26 8-62 4-84-8-10-6-10-18 0-24 10-8 22-16 34-20z" fill="url(#leather)"/>
          <path d="M262 188c16 4 34 10 44 18" stroke="#6a727c" stroke-width="3" fill="none" stroke-linecap="round" opacity="0.35"/>
        </g>

        <!-- hotspot outlines -->
        <rect class="hotspot" data-zone="headrest" x="116" y="18" width="72" height="48" rx="12" tabindex="0" role="button" aria-label="Headrest"/>
        <rect class="hotspot" data-zone="lumbar" x="78" y="72" width="78" height="92" rx="14" tabindex="0" role="button" aria-label="Lumbar"/>
        <rect class="hotspot" data-zone="full" x="108" y="148" width="132" height="58" rx="14" tabindex="0" role="button" aria-label="Full seat"/>
        <rect class="hotspot" data-zone="footrest" x="236" y="160" width="86" height="52" rx="14" tabindex="0" role="button" aria-label="Footrest"/>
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
      this._render();
    }

    set hass(hass) {
      this._hass = hass;
      this._render();
    }

    get hass() {
      return this._hass;
    }

    getCardSize() {
      return 6;
    }

    connectedCallback() {
      this._render();
    }

    disconnectedCallback() {
      Object.values(this._animTimers).forEach((id) => clearTimeout(id));
      this._animTimers = {};
    }

    _entities() {
      return resolveEntities(this._hass, this._config);
    }

    _call(domain, service, entityId, data = {}) {
      if (!this._hass || !entityId) return;
      return this._hass.callService(domain, service, { entity_id: entityId, ...data });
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

    _bind() {
      const root = this.shadowRoot;
      root.querySelectorAll("[data-action]").forEach((el) => {
        el.addEventListener("click", (ev) => {
          ev.preventDefault();
          el.classList.add("is-pressed");
          setTimeout(() => el.classList.remove("is-pressed"), 160);
          const action = el.getAttribute("data-action");
          const zone = el.getAttribute("data-zone");
          const dir = el.getAttribute("data-dir");
          if (action === "move") this._move(zone, dir);
          else if (action === "stop") this._stopAll();
          else if (action === "memory") this._memory(Number(el.getAttribute("data-memory")));
          else if (action === "rgb") {
            const rgb = el.getAttribute("data-rgb").split(",").map(Number);
            this._setRgb(rgb);
          } else if (action === "rgb-off") this._rgbOff();
        });
      });

      root.querySelectorAll(".hotspot").forEach((el) => {
        const zone = el.getAttribute("data-zone");
        el.addEventListener("click", () => this._move(zone, "open"));
        el.addEventListener("keydown", (ev) => {
          if (ev.key === "Enter" || ev.key === " ") {
            ev.preventDefault();
            this._move(zone, "open");
          }
        });
      });
    }

    _render() {
      if (!this.shadowRoot) return;
      const entities = this._entities();
      const title = deviceTitle(this._hass, this._config, entities);
      const hasAny =
        entities.cover_all ||
        entities.cover_headrest ||
        entities.cover_lumbar ||
        entities.cover_footrest ||
        entities.memory_1 ||
        entities.memory_2;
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
                    <button class="pill" data-action="memory" data-memory="1" ${entities.memory_1 ? "" : "disabled"}>
                      <svg viewBox="0 0 24 24"><path fill="currentColor" d="M6 4h9a2 2 0 0 1 2 2v14l-6.5-3L4 20V6a2 2 0 0 1 2-2z"/></svg>
                      Memory 1
                    </button>
                    <button class="pill" data-action="memory" data-memory="2" ${entities.memory_2 ? "" : "disabled"}>
                      <svg viewBox="0 0 24 24"><path fill="currentColor" d="M6 4h9a2 2 0 0 1 2 2v14l-6.5-3L4 20V6a2 2 0 0 1 2-2z"/></svg>
                      Memory 2
                    </button>
                    <button class="stop-btn" data-action="stop" title="Stop" aria-label="Stop">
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
                              return `<button class="swatch${active ? " is-on" : ""}" data-action="rgb" data-rgb="${p.rgb.join(",")}" style="background:rgb(${p.rgb.join(",")})" title="${p.name}" aria-label="${p.name}"></button>`;
                            }).join("")}
                            <button class="rgb-off" data-action="rgb-off" title="Lights off">OFF</button>
                          </div>`
                        : `<div class="rgb-panel hidden"></div>`
                    }
                  </div>`
                : `<div class="missing">Pick a SCS Poltrone device (or map entities) in the card editor.</div>`
            }
          </div>
        </ha-card>
      `;
      this._bind();
    }

    _zoneControls(zone, label, enabled) {
      if (!enabled) return "";
      return `
        <div class="zone ${zone}">
          <div class="chev-row">
            <button class="chev" data-action="move" data-zone="${zone}" data-dir="open" title="${label} open" aria-label="${label} open">${chevron(true)}</button>
            <button class="chev" data-action="move" data-zone="${zone}" data-dir="close" title="${label} close" aria-label="${label} close">${chevron(false)}</button>
          </div>
          <div class="zone-label">${label}</div>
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
            Prefer picking a SCS Poltrone device — covers, memory buttons, and RGB (when linked) are mapped automatically. Override individual entities below if needed.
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
      description: "Interactive recliner diagram for SCS Poltrone covers, memory, and RGB.",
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
