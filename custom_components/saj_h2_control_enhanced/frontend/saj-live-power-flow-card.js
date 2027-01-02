/* SAJ H2 read-only live power-flow Lovelace card.
 * The card discovers the integration's energy-bridge entities by their
 * saj_energy_role metadata, so an empty card configuration is enough.
 */
(() => {
"use strict";
const CARD_VERSION = "0.5.49";
const TAG = "saj-live-power-flow-v" + CARD_VERSION.replaceAll(".", "");
const CARD_TYPE = "saj-live-power-flow-card";
if (customElements.get(TAG)) return;

const ROLES = {
  solar: "solar_production_power",
  home: "home_consumption_power",
  battery: "battery_power",
  soc: "battery_state_of_charge",
  grid: "grid_signed_power",
  gridImport: "grid_import_power",
  gridExport: "grid_export_power",
  stored: "battery_stored_energy",
  solarToday: "solar_production_energy",
  homeToday: "home_consumption_energy",
  chargedToday: "battery_charged_energy",
  dischargedToday: "battery_discharged_energy",
  gridImportToday: "grid_import_energy_estimate",
  gridExportToday: "grid_export_energy_estimate"
};
const OPTIONAL_FRIENDLY = /battery.*(stored|estimated).*energy/i;
const unavailable = state => !state || ["unknown", "unavailable", ""].includes(String(state.state));
const numberState = state => {
  if (unavailable(state)) return null;
  const value = Number(state.state);
  return Number.isFinite(value) ? value : null;
};
const todayValue = state => {
  const value = Number(state?.attributes?.today_kwh);
  if (Number.isFinite(value) && value >= 0) return value;
  if (state?.entity_id?.startsWith("sensor.saj_h2_safe_monitor_") &&
      state.entity_id.endsWith("_today")) {
    const direct = Number(state.state);
    return Number.isFinite(direct) && direct >= 0 ? direct : null;
  }
  return null;
};
const fmtPower = value => value === null ? "—" :
  Math.abs(value) >= 1000 ? (Math.abs(value) / 1000).toFixed(2) + " kW" :
  Math.round(Math.abs(value)).toLocaleString() + " W";
const fmtEnergy = value => value === null ? "—" :
  value.toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2}) + " kWh";

const CSS = `
:host{display:block;color:var(--primary-text-color,#fff)}
ha-card{padding:16px;background:var(--ha-card-background,var(--card-background-color,#1c1f23));border-radius:16px}
.heading{display:flex;align-items:center;justify-content:space-between;gap:8px;margin:0 0 4px}
h2{font-size:19px;margin:0}.muted{color:var(--secondary-text-color,#aaa);font-size:11px;line-height:1.5}
.flow{width:100%;overflow:hidden}.flow svg{display:block;width:100%;max-width:900px;height:auto;margin:auto;overflow:visible}
.sajFlowMoving{animation:sajLiveFlow 1s linear infinite}@keyframes sajLiveFlow{to{stroke-dashoffset:-28}}
@media(prefers-reduced-motion:reduce){.sajFlowMoving{animation:none}}
`;

function stateFor(hass, role, cfg) {
  const configured = cfg?.entities?.[role] || cfg?.[role];
  if (configured && hass.states?.[configured]) return hass.states[configured];
  const directToday = {
    solarToday: "sensor.saj_h2_safe_monitor_solar_today",
    homeToday: "sensor.saj_h2_safe_monitor_home_today",
    chargedToday: "sensor.saj_h2_safe_monitor_battery_charge_today",
    dischargedToday: "sensor.saj_h2_safe_monitor_battery_discharge_today",
  }[role];
  if (directToday && hass.states?.[directToday]) return hass.states[directToday];
  const states = Object.values(hass.states || {});
  return states.find(state => state.attributes?.saj_energy_role === ROLES[role]) ||
    (role === "stored" ? states.find(state => OPTIONAL_FRIENDLY.test(
      String(state.attributes?.friendly_name || ""))) : null);
}

function valuesFor(hass, cfg) {
  const states = {};
  for (const key of Object.keys(ROLES)) states[key] = stateFor(hass, key, cfg);
  const imp = numberState(states.gridImport);
  const exp = numberState(states.gridExport);
  const signed = numberState(states.grid);
  return {
    solar: numberState(states.solar), home: numberState(states.home),
    battery: numberState(states.battery), soc: numberState(states.soc),
    stored: numberState(states.stored),
    grid: signed !== null ? signed : (imp === null || exp === null ? null : imp - exp),
    today: {
      solar: todayValue(states.solarToday), home: todayValue(states.homeToday),
      charge: todayValue(states.chargedToday), discharge: todayValue(states.dischargedToday),
      import: todayValue(states.gridImportToday), export: todayValue(states.gridExportToday)
    }
  };
}

class SajLivePowerFlowCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode:"open"});
    this._cfg = {};
    this._hass = null;
    this._signature = "";
  }
  setConfig(config) {
    if (config && typeof config !== "object") throw new Error("SAJ Live Power Flow config must be an object");
    this._cfg = config || {};
    this.render();
  }
  set hass(hass) {
    this._hass = hass;
    const keys = Object.keys(ROLES);
    const signature = keys.map(key => {
      const id = this._cfg?.entities?.[key] || this._cfg?.[key] || "";
      const state = id ? hass.states?.[id] : stateFor(hass, key, this._cfg);
      return (state?.entity_id || id) + ":" + (state?.state || "") + ":" + (state?.attributes?.today_kwh ?? "");
    }).join("|");
    if (signature !== this._signature) {
      this._signature = signature;
      this.render();
    }
  }
  getCardSize() { return 9; }
  // Home Assistant's card picker serializes this stub into the new card.
  // Keep it non-empty so picker flows that reject an empty custom-card
  // configuration still create a valid card.
  getStubConfig() { return {title: "Live Power Flow"}; }
  render() {
    if (!this.shadowRoot || !this._hass) return;
    const values = valuesFor(this._hass, this._cfg);
    const title = typeof this._cfg.title === "string" && this._cfg.title.trim() ? this._cfg.title.trim() : "Live Power Flow";
    const card = document.createElement("ha-card");
    const heading = document.createElement("div");
    heading.className = "heading";
    const h2 = document.createElement("h2"); h2.textContent = title;
    const cadence = document.createElement("span"); cadence.className = "muted"; cadence.textContent = "Read-only · live monitor";
    heading.append(h2, cadence);
    const flow = document.createElement("div"); flow.className = "flow";
    flow.append(this._svg(values));
    const foot = document.createElement("div"); foot.className = "muted";
    foot.textContent = "Live power · Energy today (kWh) · *Grid direction provisional";
    card.append(heading, flow, foot);
    const style = document.createElement("style"); style.textContent = CSS;
    this.shadowRoot.replaceChildren(style, card);
  }
  _svg(values) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 460 420"); svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", "Live solar, grid, home and battery power flow");
    const make = (tag, attrs = {}, text) => {
      const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
      for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, String(value));
      if (text !== undefined) node.textContent = text;
      svg.append(node); return node;
    };
    const label = (x, y, text, size = 12, color = "currentColor", weight = "normal") =>
      make("text", {x, y, fill: color, "font-size": size, "font-weight": weight, "text-anchor": "middle"}, text);
    const line = (d, power, color, reverse = false) => {
      make("path", {d, fill: "none", stroke: color, "stroke-width": 2, opacity: .28});
      if (power === null || Math.abs(power) <= 15) return;
      const path = make("path", {d, fill: "none", stroke: color, "stroke-width": 3, "stroke-dasharray": "5 9", "stroke-linecap": "round", class: "sajFlowMoving"});
      path.style.animationDuration = Math.max(.35, 2.2 / (1 + Math.abs(power) / 1800)) + "s";
      path.style.animationDirection = reverse ? "reverse" : "normal";
    };
    const node = (x, y, color, name, power, status, icon, details) => {
      make("rect", {x:x-70, y:y-58, width:140, height:116, rx:13, fill:color, "fill-opacity":.08, stroke:color, "stroke-opacity":.6});
      make("path", {d:icon, transform:"translate(" + x + " " + (y-39) + ")", stroke:color, "stroke-width":1.8, fill:"none", "stroke-linejoin":"round", "stroke-linecap":"round"});
      label(x, y-15, name, 12); label(x, y+3, fmtPower(power), 16, color, "bold"); label(x, y+17, status, 10);
      make("path", {d:`M${x-58} ${y+23} H${x+58}`, stroke:color, opacity:.3});
      details.forEach((text, index) => label(x, y+34+index*10, text, 9));
    };
    const yellow="#d49b00", purple="#9474d9", blue="#328bd0", green="#259b62";
    const {solar, home, battery, soc, grid, today} = values;
    line("M230 122 V188", solar, yellow);
    line("M144 210 H208", grid, purple, grid !== null && grid < 0);
    line("M252 210 H316", home, blue);
    line("M230 232 V298", battery, green, battery !== null && battery > 0);
    node(230,64,yellow,"Solar PV",solar,solar===null?"Unavailable":solar>15?"Generating":"Idle","M-17 8 L-12 -10 H12 L17 8 Z M-14 -1 H14 M-5 -10 L-6 8 M5 -10 L6 8 M0 8 V13 M-8 13 H8",["Generated today: "+fmtEnergy(today.solar)]);
    node(74,210,purple,"Grid",grid,grid===null?"Unavailable":grid>15?"Import*":grid< -15?"Export*":"Idle","M-13 13 L0 -15 L13 13 M-8 2 H8 M-12 -5 H12 M-8 2 L13 13 M8 2 L-13 13",["Imported: "+fmtEnergy(today.import),"Exported: "+fmtEnergy(today.export)]);
    node(386,210,blue,"Home",home,home===null?"Unavailable":"Consumption","M-15 0 L0 -13 L15 0 M-11 -3 V12 H11 V-3 M-3 12 V3 H3 V12",["Used today: "+fmtEnergy(today.home)]);
    node(230,356,green,"Battery"+(soc===null?"":" · "+soc.toFixed(0)+"%"),battery,battery===null?"Unavailable":battery>15?"Discharging":battery< -15?"Charging":"Idle","M-17 -8 H15 V8 H-17 Z M15 -3 H19 V3 H15 M-12 0 H10",["Stored: "+fmtEnergy(values.stored),"Charged: "+fmtEnergy(today.charge),"Discharged: "+fmtEnergy(today.discharge)]);
    make("circle",{cx:230,cy:210,r:22,fill:"var(--card-background-color,#fff)",stroke:"var(--divider-color,#999)","stroke-width":2});
    make("path",{d:"M217 210 Q223 196 230 210 T243 210",fill:"none",stroke:"currentColor","stroke-width":2});
    label(230,253,"SAJ H2",11);
    return svg;
  }
}
customElements.define(TAG, SajLivePowerFlowCard);
if (!customElements.get(CARD_TYPE)) customElements.define(CARD_TYPE, class extends SajLivePowerFlowCard {});
window.customCards = window.customCards || [];
if (!window.customCards.some(card => card.type === CARD_TYPE)) window.customCards.push({
  type: CARD_TYPE,
  name: "SAJ Live Power Flow",
  description: "Read-only live Solar PV, Grid, Home and Battery energy-flow diagram.",
  preview: true
});
})();
