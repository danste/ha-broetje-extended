/* Lovelace card: keep each Brötje entity's explanation beside its value. */
class BroetjeParameterCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
  }

  setConfig(config) {
    this._config = config || {};
    if (this._hass) this._render();
  }

  set hass(hass) {
    this._hass = hass;
    if (this._config) this._render();
  }

  getCardSize() {
    return Math.max(2, (this._visibleCount || this._config?.entities?.length || 5) * 2);
  }

  _render() {
    const config = this._config;
    const states = this._hass.states;
    const ids = config.entities || Object.keys(states).filter((id) =>
      states[id].attributes?.beschreibung &&
      Number.isInteger(states[id].attributes?.register_address) &&
      (id.startsWith("sensor.") || id.startsWith("binary_sensor.") ||
       id.startsWith("number.") || id.startsWith("select."))
    ).sort();
    this._visibleCount = ids.length;

    const card = document.createElement("ha-card");
    card.header = config.title || "Brötje-Parameter";
    const style = document.createElement("style");
    style.textContent = `
      .row { padding: 12px 16px; border-top: 1px solid var(--divider-color); }
      .top { display: flex; gap: 12px; align-items: center; }
      .name { flex: 1; font-weight: 600; }
      .value { white-space: nowrap; }
      .description { color: var(--secondary-text-color); margin-top: 5px; line-height: 1.4; }
      .warning { color: var(--error-color); font-weight: 600; }
      button { color: var(--primary-color); background: transparent; border: 0;
        cursor: pointer; font: inherit; padding: 4px 0; margin-top: 5px; }
      .empty { padding: 16px; }
    `;
    const body = document.createElement("div");
    card.append(style, body);
    for (const id of ids) {
      const state = states[id];
      if (!state) continue;
      const row = document.createElement("div");
      row.className = "row";
      const top = document.createElement("div");
      top.className = "top";
      const name = document.createElement("span");
      name.className = "name";
      name.textContent = state.attributes.friendly_name || id;
      const value = document.createElement("span");
      value.className = "value";
      value.textContent = `${state.state}${state.attributes.unit_of_measurement ? " " + state.attributes.unit_of_measurement : ""}`;
      top.append(name, value);
      const description = document.createElement("div");
      description.className = "description";
      description.textContent = state.attributes.beschreibung || "Keine Beschreibung hinterlegt.";
      if (description.textContent.includes("WARNUNG:")) description.classList.add("warning");
      row.append(top, description);
      if (state.attributes.hmi_wertebereich) {
        const bounds = document.createElement("div");
        bounds.className = "description";
        bounds.textContent = `Display-Wertebereich: ${state.attributes.hmi_wertebereich}` +
          (state.attributes.ha_schutzbereich ? ` · HA-Schutzbereich: ${state.attributes.ha_schutzbereich}` : "");
        row.append(bounds);
      }
      const button = document.createElement("button");
      button.textContent = id.startsWith("number.") || id.startsWith("select.")
        ? "Einstellung öffnen" : "Details öffnen";
      button.addEventListener("click", () => this.dispatchEvent(new CustomEvent(
        "hass-more-info", { bubbles: true, composed: true, detail: { entityId: id } }
      )));
      row.append(button);
      body.append(row);
    }
    if (!body.children.length) {
      const empty = document.createElement("div");
      empty.className = "empty";
      empty.textContent = "Keine passenden Entitäten geladen.";
      body.append(empty);
    }
    this.shadowRoot.replaceChildren(card);
  }
}

if (!customElements.get("broetje-parameter-card")) {
  customElements.define("broetje-parameter-card", BroetjeParameterCard);
}
window.customCards = window.customCards || [];
window.customCards.push({ type: "broetje-parameter-card", name: "Brötje-Parameter mit Beschreibung",
  description: "Zeigt Brötje-Werte und ihre Erklärungen dauerhaft zusammen an." });
