const cameras = [
  ["Garden", "camera.example_house_garden_fluent"],
  ["Doorbell", "camera.example_house_doorbell_fluent"],
  ["Kitchen", "camera.kitchen_video", "camera.kitchen_example_house_kitchen_snapshots_fluent"],
  ["Living Room", "camera.living_video", "camera.example_house_living_room_snapshots_fluent"],
];
function archive(room, sources) {
  const id = ["Kitchen","Living Room","Garage"].includes(room)
    ? "media-source://indoor_video/" + room.replace(" ", "-")
    : sources.find(c => c.title.endsWith(room)).media_content_id;
  return "/media-browser/browser/" + encodeURIComponent("playlist," + id);
}

const garage = "camera.garage_example_house_garage_inside_profile_1";

// Some ONVIF cameras issue fresh profile tokens on reconnect. HA keeps
// the previous entities as unavailable, even when the device is online.
function garageCamera({states,entities}) {
  const device = entities?.[garage]?.device_id;
  return Object.keys(states).find(id => {
    if (!id.startsWith("camera.") || !states[id].state ||
        ["unknown","unavailable"].includes(states[id].state)) return false;
    if (id === garage) return true;
    if (device && entities[id]?.device_id) return entities[id].device_id === device;
    return /^camera\.garage_example_house_garage_inside_(?:happytimesoft_ipcamera_)?profile_1(?:_\d+)?$/.test(id);
  });
}

class HouseCameraIndex extends HTMLElement {
  set hass(ha) {
    this.ha = ha;
    if (this.isConnected && !this.shadowRoot) this.build();
    if (this.menu) this.menu.hass = ha;
    this.updateGarage();
  }
  updateGarage() {
    if (this.garageButton) {
      this.garageId = garageCamera(this.ha);
      const unavailable = !this.garageId;
      this.garageButton.disabled = unavailable;
      this.garageButton.textContent = unavailable ? "Unavailable" : "View live";
    }
  }
  set narrow(value) {
    this.small = value;
    if (this.menu) this.menu.narrow = value;
  }
  connectedCallback() { if (this.ha && !this.shadowRoot) this.build(); }
  disconnectedCallback() { this.shadowRoot?.querySelectorAll("video").forEach(v => v.pause()); }
  async browse(media_content_id) {
    return (await this.ha.callWS({type:"media_source/browse_media",media_content_id})).children;
  }
  live(entityId) {
    this.dispatchEvent(new CustomEvent("hass-more-info",{bubbles:true,composed:true,detail:{entityId}}));
  }
  build() {
    const page = this.attachShadow({mode:"open"});
    page.innerHTML = `<style>
      :host{display:block;height:100%;overflow:auto;color:var(--primary-text-color)}
      header{display:flex;align-items:center;gap:12px;height:56px;padding-inline:8px;font-size:20px}
      main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,350px),1fr));gap:16px;
        grid-auto-rows:max-content;align-items:start;max-width:1000px;margin:auto;padding:12px 16px 64px}
      article{background:var(--card-background-color);border:1px solid var(--divider-color);border-radius:14px;overflow:hidden}
      img[hidden]{display:none}
      img,video{display:block;width:100%;aspect-ratio:16/9;object-fit:contain;background:#111;color:white}
      h2{font-size:18px;margin:14px 16px 6px}
      nav,section{display:flex;flex-wrap:wrap;gap:8px;padding:8px 16px 16px}
      nav>*{flex:1}
      button,a,select{display:grid;place-items:center;min-height:44px;padding:0 10px;border:0;border-radius:10px;
        background:var(--secondary-background-color);color:inherit;cursor:pointer;font:inherit;text-decoration:none}
      nav button:first-child{background:var(--primary-color);color:var(--text-primary-color,white)}
      .garage{grid-column:1/-1;display:flex;align-items:center;justify-content:space-between;padding:14px 16px;gap:12px}
      .garage h2{margin:0}
      .garage nav{padding:0;flex:1;max-width:400px}.garage button{white-space:nowrap}
      @media(max-width:440px){.garage{display:block}.garage nav{margin-top:12px}}
      .garage button:disabled{opacity:.6;cursor:default}
      section:empty{display:none}
      button:hover,a:hover{filter:brightness(.9)}
    </style><header><ha-menu-button></ha-menu-button>Camera</header><main></main>`;
    this.menu = page.querySelector("ha-menu-button");
    this.menu.hass = this.ha;
    this.menu.narrow = this.small;
    for (const [room, entityId, snapshot] of cameras) {
      const card = document.createElement("article");
      card.innerHTML = `<img><h2></h2><nav><button>View live</button><button>Recordings</button></nav><section></section>`;
      card.querySelector("h2").textContent = room;
      const img = card.querySelector("img");
      img.alt = room + " snapshot";
      const url = this.ha.states[snapshot || entityId]?.attributes.entity_picture;
      if (url) img.src = url;
      else img.hidden = true;
      const [live, recordings] = card.querySelectorAll("button");
      live.onclick = () => this.live(entityId);
      const box = card.querySelector("section");
      recordings.onclick = async () => {
        recordings.disabled = true;
        try {
          const sources = snapshot ? [] : await this.browse("media-source://reolink");
          location.assign(archive(room, sources));
        } catch {
          box.textContent = "Could not load recordings. Please try again.";
        } finally {
          recordings.disabled = false;
        }
      };
      page.querySelector("main").append(card);
    }
    // Only open the ONVIF stream on demand. The archive also works offline.
    const row = document.createElement("article");
    row.className = "garage";
    row.innerHTML = '<h2>Garage</h2><nav><button disabled>View live</button><button>Recordings</button></nav>';
    row.querySelector("button:last-child").onclick = () => location.assign(archive("Garage"));
    this.garageButton = row.querySelector("button");
    this.garageButton.onclick = () => this.live(this.garageId);
    page.querySelector("main").append(row);
    this.updateGarage();
  }
}
customElements.define("house-camera-index", HouseCameraIndex);
