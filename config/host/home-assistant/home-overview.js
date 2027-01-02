// Small, read-only status summary with explicit controls for the two household lights.
const profile = "input_select.camera_profile";
const lights = [
  ["Bedroom", "light.bedroom_light", "lamp"],
  ["Garden", "switch.garden_light", "lantern"],
];
const climate = "climate.bedroom_room_1", water = "water_heater.hot_water_hot_water";
const paths = {
  menu:"M3 6h18M3 12h18M3 18h18",
  lamp:"M8 3h8l4 11H4zM12 14v7m-4 0h8m1-7v4",
  lantern:"M12 2v3M4 9l8-4 8 4zM6 9l2 11h8l2-11M12 13v3",
  heat:"M14 4a3 3 0 0 0-6 0v10a5 5 0 1 0 6 0zM11 10v8m7-13h3m-3 4h2",
  water:"M12 2C9 7 5 11 5 15a7 7 0 1 0 14 0c0-4-4-8-7-13ZM9 15q0 2 2 3",
  camera:"M3 5h12v14H3zM15 10l6-4v12l-6-4",
  arrow:"M9 5l7 7-7 7",
  wifi:"M2 8q10-9 20 0M5 12q7-6 14 0M8 16q4-3 8 0M12 20h.1",
};
const icon = name => `<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[name]}"/></svg>`;
const landscape = `<svg class="land" aria-hidden="true" viewBox="0 0 340 154">
  <defs>
    <g id="pine"><path fill="#476e65" d="M0 0l-13 34h6l-11 23h36L7 34h6Z"/><path fill="#305552" d="M0 0v65h3v-8h15L7 34h6Z"/></g>
    <g id="pane"><rect width="13" height="17" rx="1" fill="var(--glass)"/><path stroke="#795447" stroke-width="2" d="M6.5 0v17M0 8h13"/></g>
  </defs>
  <circle class="sun" cx="213" cy="42" r="23" fill="#ffce73"/>
  <path class="moon" fill="#fff9d9" d="M207 14a20 20 0 1 0 23 28 21 21 0 0 1-23-28"/>
  <path class="moon" fill="#fff" d="M159 35l2-5 2 5 5 2-5 2-2 5-2-5-5-2zM270 22l1-4 2 4 4 1-4 2-2 4-1-4-4-2z"/>
  <path fill="#fff" opacity=".65" d="M55 66q1-9 15-9 14-24 33-2 15-2 20 11ZM236 61q3-10 17-9 22-23 34 2 12 0 14 7Z"/>
  <path fill="#a3bfb3" d="M90 151Q99 85 163 87T340 56V154H0Z"/>
  <path fill="#739c88" d="M96 154Q122 123 174 118T340 76V154Z"/>
  <use href="#pine" transform="translate(105 65) scale(.95)"/><use href="#pine" transform="translate(128 48) scale(1.15)"/>
  <path fill="#a65740" d="M226 52h13v32h-13Z"/><path fill="#643f37" d="M224 49h17v5h-17Z"/>
  <path fill="#edb887" d="M147 87h117v50H147Z"/><path fill="#ab5441" d="M136 93l34-34h66l36 34Z"/>
  <path fill="#fff1cd" d="M142 133V89l29-29 29 29v44Z"/><path stroke="#673e39" stroke-width="5" fill="none" d="M134 95l37-38 37 38h61"/>
  <path fill="#42615d" d="M163 133v-27a8 8 0 0 1 16 0v27Z"/><circle cx="175" cy="116" r="1.3" fill="#ffde87"/>
  <use href="#pane" x="165" y="74"/><use href="#pane" x="211" y="102"/><use href="#pane" x="239" y="102"/>
  <use href="#pine" transform="translate(305 36) scale(1.6)"/><use href="#pine" transform="translate(278 68) scale(1.1)"/>
  <path fill="#58836b" d="M82 154Q126 123 177 130T340 105V154Z"/>
  <path fill="#eed6a7" d="M165 129q-3 8-35 11t-45 14h62q-5-6 17-11t13-14Z"/>
  <path fill="#355f53" d="M188 154q9-16 31-12 7-12 23-8 13-21 34-6 9-5 19-1 20-24 45-12v39Z"/>
</svg>`;
const style = `
  :host{display:block;height:100%;overflow:auto;background:#111;--ink:#e1e1e1;--muted:#9b9b9b;--accent:var(--primary-color,#03a9f4);color:var(--ink);--primary-text-color:var(--ink);color-scheme:dark;font:15px/1.35 Roboto,system-ui,sans-serif}
  *{box-sizing:border-box}
  main{max-width:936px;margin:auto;padding:22px clamp(14px,4vw,36px) 44px}
  header,.row,button,a{display:flex;align-items:center}
  header,.row{justify-content:space-between}
  header{margin-bottom:18px}
  header>div{display:flex;align-items:center;gap:8px}
  .drawer{width:44px;height:44px;justify-content:center;margin-left:-10px}ha-menu-button:defined+.drawer{display:none}
  ha-menu-button{margin-left:-10px;--app-header-text-color:var(--ink)}
  h1,h2{margin:0;font-weight:600;letter-spacing:-.035em}
  h1{font-size:30px}h2{font-size:19px}
  time,small{font-size:14px;color:var(--muted)}
  svg{width:24px;height:24px;flex:none}
  button,a{font:inherit;cursor:pointer;color:inherit;text-decoration:none;border:0;background:none;text-align:left;padding:0;touch-action:manipulation}
  :focus-visible{outline:3px solid var(--accent);outline-offset:2px}
  button:disabled{opacity:.55;cursor:default}
  .weather{background:linear-gradient(110deg,#1c1c1c 24%,#314b58);width:100%;position:relative;overflow:hidden;border-radius:22px;padding:19px 24px;--glass:#91afb3}
  .night{background:linear-gradient(110deg,#1c1c1c 24%,#222e40 65%,#304562);--glass:#ffdc86}
  .night .land{filter:brightness(.78) saturate(.8)}
  .land{mask-image:linear-gradient(to right,transparent 22%,black 47%);position:absolute;bottom:0;right:0;height:108%;width:auto;pointer-events:none}
  .weather:not(.night) .moon,.night .sun{display:none}
  .forecast{position:relative;display:grid;gap:2px}
  #temp{font-size:40px;letter-spacing:-.05em;font-weight:550;line-height:1.1}
  #condition{font-weight:500}
  #presence{display:flex;align-items:center;gap:6px;margin-top:14px;font-size:13px}
  #presence svg{width:16px;height:16px}
  .groups{display:grid;grid-template-columns:1fr 1fr;gap:20px}
  .row{height:48px;margin-top:12px}
  .pair{display:grid;grid-template-columns:1fr 1fr;gap:10px}
  .card,a,.weather{border:1px solid #e1e1e11f;border-radius:var(--ha-card-border-radius,12px)}
  .card,a{background:#1c1c1c}
  .card{position:relative;min-width:0}
  .card>button:first-child{display:grid;gap:4px;width:100%;padding:16px}
  .card svg{margin-bottom:10px;color:var(--accent)}
  .card b{font-weight:550}
  .on svg{color:var(--state-light-active-color,#ffc107)}
  .toggle{position:absolute;right:4px;top:4px;min-width:52px;min-height:48px;justify-content:center}
  .toggle:before{content:"";width:37px;height:22px;border-radius:16px;background:#626262}
  .toggle:after{content:"";position:absolute;width:16px;height:16px;border-radius:50%;background:white;transform:translateX(-7px)}
  .on .toggle:before{background:var(--accent)}.on .toggle:after{transform:translateX(7px)}
  .card .arrow{position:absolute;right:14px;top:19px;width:16px;height:16px;color:var(--muted)}
  a{min-height:56px;margin-top:20px;padding:0 16px;gap:12px;font-weight:550}
  a svg:first-child{color:var(--accent)}
  a svg:last-child{margin-left:auto;width:16px;height:16px;color:var(--muted)}
  a:hover{background:#282828}
  .profile .row{margin-top:8px}
  #armed{display:flex;align-items:center;gap:6px}
  #armed:before{content:"";width:7px;height:7px;border-radius:50%;background:currentColor}
  #armed[data-active=true]{color:#65d6a4}
  .modes{display:grid;grid-template-columns:repeat(3,1fr);background:#1c1c1c;border:1px solid #e1e1e11f;border-radius:12px;padding:4px;gap:4px}
  .modes button{min-height:44px;justify-content:center;border-radius:9px;font-weight:500}
  .modes button[aria-pressed=true]{color:#87d8ff;background:#123d52}
  .modes button:disabled[aria-pressed=true]{opacity:1}
  .profile+a{margin-top:12px}
  #error{color:#ff938a}
  @media(max-width:790px){
    .groups{grid-template-columns:1fr;gap:0}
    main{max-width:560px;padding-top:12px}
    header{margin-bottom:12px}
    .row{margin-top:6px}
    .card>button:first-child{padding:13px 14px;gap:2px}
    .card svg{margin-bottom:7px}
    .weather{padding:15px 17px}
    .land{height:auto;width:min(82%,345px);right:-3%}
    small{font-size:13px}
    h1{font-size:26px}
    #temp{font-size:35px}
  }
  @media(max-width:370px){.card>button:first-child{padding:12px 10px}time{font-size:12px}.land{right:-9%}}
`;
const conditions = {partlycloudy:"Partly cloudy", "clear-night":"Clear night", "lightning-rainy":"Thunderstorms",
  "snowy-rainy":"Sleet", windy:"Windy", "windy-variant":"Windy", pouring:"Heavy rain"};
const available = state => state && !["unavailable","unknown"].includes(state.state);
const temp = t => Number.isFinite(t) ? Number(t.toFixed(1)) + "°C" : "—";
function tile(name, id, symbol, toggle=false) {
  return `<div class="card"><button data-open="${id}">${icon(symbol)}<b>${name}</b><small>—</small>
    ${toggle ? "" : icon("arrow").replace("<svg ", '<svg class="arrow" ')}</button>
    ${toggle ? `<button class="toggle" role="switch" aria-label="${name} light" data-toggle="${id}"></button>` : ""}
    </div>`;
}
class HouseOverview extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode:"open"});
    this.shadowRoot.innerHTML = `<style>${style}</style>
    <main>
      <header><div><ha-menu-button></ha-menu-button><button class="drawer" aria-label="Menu">${icon("menu")}</button><h1>Home</h1></div><time></time></header>
      <button class="weather" data-open="weather.home">${landscape}
        <span class="forecast"><span id="temp"></span><span id="condition"></span>
        <span id="presence">${icon("wifi")}<span></span></span></span>
      </button>
      <div class="groups">
        <section><div class="row"><h2>Lights</h2><small id="count"></small></div>
          <div class="pair">${lights.map(l=>tile(...l,true)).join("")}</div></section>
        <section><div class="row"><h2>Heating &amp; water</h2></div>
          <div class="pair">${tile("Heating",climate,"heat")}${tile("Hot water",water,"water")}</div></section>
      </div>
      <div id="error" role="alert"></div>
      <section class="profile">
        <div class="row"><h2 id="profile-title">Camera profile</h2><small id="armed" role="status"></small></div>
        <div class="modes" role="group" aria-labelledby="profile-title">
          <button data-mode="Home">Home</button>
          <button data-mode="Away">Away</button>
          <button data-mode="Auto">Auto</button>
        </div>
      </section>
      <a href="/camera">${icon("camera")}Cameras ${icon("arrow")}</a>
    </main>`;
    this.menu = this.get("ha-menu-button");
    this.get(".drawer").onclick = () => this.dispatchEvent(new CustomEvent("hass-toggle-menu",{bubbles:true,composed:true}));
    for (const button of this.shadowRoot.querySelectorAll("[data-open]")) {
      button.onclick = () => this.dispatchEvent(new CustomEvent("hass-more-info",{
        bubbles:true, composed:true, detail:{entityId:button.dataset.open}
      }));
    }
    for (const button of this.shadowRoot.querySelectorAll("[data-toggle]")) {
      button.onclick = async () => {
        const id = button.dataset.toggle;
        this.write("#error","");
        button.disabled = true;
        button.setAttribute("aria-busy","true");
        try {
          await this.ha.callService(id.split(".")[0],this.ha.states[id]?.state==="on"?"turn_off":"turn_on",{entity_id:id});
        } catch {
          this.write("#error","Couldn’t change the "+button.getAttribute("aria-label").toLowerCase()+". Check the connection and retry.");
        } finally {
          button.removeAttribute("aria-busy");
          this.update();
        }
      };
    }
    this.modes = this.shadowRoot.querySelectorAll("[data-mode]");
    for (const button of this.modes) {
      button.onclick = async () => {
        const option = button.dataset.mode;
        if (this.busy || this.ha.states[profile]?.state === option) return;
        this.write("#error","");
        this.busy = true;
        this.update();
        try {
          await this.ha.callService("input_select","select_option",{entity_id:profile,option});
        } catch {
          this.write("#error","Couldn’t change the camera profile. Check your connection and try again.");
        } finally {
          this.busy = false;
          this.update();
        }
      };
    }
    this.get("a").onclick = e => {
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      history.pushState(null,"","/camera");
      window.dispatchEvent(new Event("location-changed"));
    };
  }
  get(selector) { return this.shadowRoot.querySelector(selector); }
  write(selector, text) {
    const el = this.get(selector);
    if (el.textContent !== text) el.textContent = text;
  }
  set narrow(v) { this.menu.narrow = v; }
  set hass(ha) {
    this.ha = this.menu.hass = ha;
    this.update();
  }
  update() {
    const states = this.ha.states;
    const weather = states["weather.home"], presence = states["sensor.household_wifi_presence"]?.state;
    this.write("time",new Date().toLocaleDateString("en-GB",{weekday:"short",day:"numeric",month:"long",timeZone:this.ha.config.time_zone}));
    this.get(".weather").classList.toggle("night",states["sun.sun"]?.state==="below_horizon");
    this.write("#temp",temp(weather?.attributes.temperature));
    this.write("#condition",available(weather) ? conditions[weather.state] || weather.state[0].toUpperCase()+weather.state.slice(1) : "Weather unavailable");
    this.write("#presence span",presence==="home"?"Someone home":presence==="not_home"?"Away":"Presence unknown");
    const selected = states[profile]?.state;
    const effective = states["sensor.camera_profile_state"]?.state;
    for (const button of this.modes) {
      button.disabled = !!this.busy || !available(states[profile]);
      button.setAttribute("aria-pressed", String(selected === button.dataset.mode));
    }
    this.write("#armed",this.busy ? "Updating…" : effective === "not_home" ? "Armed" :
      effective === "home" ? "Disarmed" : "Presence unknown");
    this.get("#armed").dataset.active = String(effective === "not_home");
    let count=0, known=0;
    for (const [,id] of lights) {
      const state=states[id], on=state?.state==="on";
      const button=this.get(`[data-toggle="${id}"]`);
      button.parentElement.classList.toggle("on",on);
      button.setAttribute("aria-checked",String(on));
      button.disabled=!available(state)||button.hasAttribute("aria-busy");
      const bright=state?.attributes.brightness;
      this.write(`[data-open="${id}"] small`,!available(state)?"Unavailable":!on?"Off":bright?"On · "+Math.round(bright/2.55)+"%":"On");
      if (on) count++;
      if (available(state)) known++;
    }
    this.write("#count",known<lights.length?"":count===0?"All off":count+" on");
    const heat=states[climate], boiler=states[water], power=states["binary_sensor.hot_water_hot_water_power"];
    const mode=heat?.state==="off"?"Off":heat?.attributes.hvac_action==="heating"?"Heating":"Idle";
    this.write(`[data-open="${climate}"] b`,available(heat)?temp(heat.attributes.current_temperature):"Heating");
    this.write(`[data-open="${climate}"] small`,!available(heat)?"Unavailable":mode==="Off"?"Heating off":mode+" · "+temp(heat.attributes.temperature)+" target");
    this.get(`[data-open="${climate}"]`).setAttribute("aria-label","Heating, "+this.get(`[data-open="${climate}"]`).textContent.trim());
    const waterMode={auto:"Auto",heat:"Manual",off:"Off"}[boiler?.state];
    this.write(`[data-open="${water}"] small`,!available(boiler)?"Unavailable":(waterMode||"Unknown")+
      (available(power)&&waterMode!=="Off"?(power.state==="on"?" · Heating":" · Idle"):""));
  }
}
customElements.define("house-overview",HouseOverview);
