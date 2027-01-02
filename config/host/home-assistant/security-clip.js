const garageAnchor = "camera.garage_example_house_garage_inside_profile_1";

// Some ONVIF cameras issue fresh profile tokens on reconnect. HA keeps
// the previous entities as unavailable, even when the device is online.
function garageCamera({states,entities}) {
  const device = entities?.[garageAnchor]?.device_id;
  return Object.keys(states).find(id => {
    if (!id.startsWith("camera.") || !states[id].state ||
        ["unknown","unavailable"].includes(states[id].state)) return false;
    if (id === garageAnchor) return true;
    if (device && entities[id]?.device_id) return entities[id].device_id === device;
    return /^camera\.garage_example_house_garage_inside_(?:happytimesoft_ipcamera_)?profile_1(?:_\d+)?$/.test(id);
  });
}

const cameras = {
  Kitchen: "camera.kitchen_video",
  "Living-Room": "camera.living_video",
  Garden: "camera.example_house_garden_fluent",
};
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
// Reolink's DAY and FILE fields use the camera's local wall clock.
function seconds(stamp) {
  const [year, month, day, hour, minute, second] = stamp.match(/^(.{4})(..)(..)(..)(..)(..)$/).slice(1);
  return Date.UTC(year, month-1, day, hour, minute, second)/1000;
}
function matchClip(items, at) {
  const hits = [];
  for (const item of items) {
    const [type,,,,,start,end] = item.media_content_id.split("|");
    if (!type.endsWith("/FILE") || !start || !end) continue;
    const offset = at - seconds(start);
    if (offset >= -3 && at <= seconds(end) && seconds(end)>seconds(start))
      hits.push({id:item.media_content_id, offset});
  }
  return hits.sort((a,b) => (a.offset<0)-(b.offset<0) || a.offset-b.offset)[0];
}

function london(date) {
  const parts = new Intl.DateTimeFormat("en-GB", {timeZone:"Europe/London", year:"numeric",
    month:"2-digit", day:"2-digit", hour:"2-digit", minute:"2-digit", second:"2-digit",
    hourCycle:"h23"}).formatToParts(date);
  const {year,month,day,hour,minute,second}=Object.fromEntries(parts.map(p=>[p.type,p.value]));
  return {folder:month+day+year, day:[year,month,day].join("|"), time:hour+minute+second};
}
const indoorRoot="media-source://media_source/local/Security";
function todayLink(garden, today, room) {
  const ids=garden ? ["playlist,media-source://reolink/DAY|"+garden[1]+"|0|sub|"+today.day]
    : ["playlist,media-source://indoor_video/"+room,"playlist,media-source://indoor_video/"+room+"/"+today.folder];
  return "/media-browser/browser/"+ids.map(encodeURIComponent).join("/");
}

class SecurityClip extends HTMLElement {
  set hass(value) {
    this.ha = value;
    if (this.isConnected) this.loadClip();
  }
  connectedCallback() { if (this.ha) this.loadClip(); }
  disconnectedCallback() {
    this.current = null;
    this.hls?.destroy();
    this.replaceChildren();
  }
  async garden(entry, stamp, current) {
    const at = seconds(stamp);
    const days = new Set([at, at-300].map(s => new Date(s*1000).toISOString().slice(0,10).replaceAll("-","|")));
    for (let n=0; n<16 && current(); n++) {
      for (const day of days) {
        const result = await this.ha.callWS({type:"media_source/browse_media",
          media_content_id:"media-source://reolink/DAY|"+entry+"|0|sub|"+day});
        if (!current()) return;
        const hit = matchClip(result.children, at);
        if (!hit) continue;
        const media = await this.ha.callWS({type:"media_source/resolve_media",media_content_id:hit.id});
        return {url:media.url, offset:Math.max(0,hit.offset-3)};
      }
      await delay(5000);
    }
  }
  async local(id, current) {
    // Notification IDs stay stable even before we know the clip's end time.
    const [room,name]=id.split("/");
    const [,ymd,hms]=name.split("-");
    const at=london(new Date(seconds(ymd+hms)*1000));
    const label={Kitchen:"Example House Kitchen","Living-Room":"Example House Living Room",Garage:"Example House Garage Inside"}[room];
    const prefix=label+"-01-"+at.time+"-";
    const folder=indoorRoot+"/"+at.folder;
    for (let i=0; i<45 && current(); i++) {
      const {children}=await this.ha.callWS({type:"media_source/browse_media", media_content_id:folder});
      for (const item of children) {
        const file=decodeURIComponent(item.media_content_id.split("/").pop());
        if (!file.startsWith(prefix) || !/^\d{6}\.mp4$/.test(file.slice(prefix.length))) continue;
        const path="/media/local/Security/"+at.folder+"/"+encodeURIComponent(file);
        const signed=await this.ha.callWS({type:"auth/sign_path",path,expires:600});
        return {url:signed.path};
      }
      await delay(2000);
    }
  }
  async loadClip() {
    // Decode the reserved local route accepted by the installed Tasker v4 project.
    const id = location.pathname.slice("/security-clip/".length)
      .replace(/^Garden\/GarageInside\/(\d{8})(\d{6})$/, "Garage/event-$1-$2-000000.mp4");
    if (this.current===id) return;
    this.disconnectedCallback();
    this.current = id;
    const current = () => this.current===id;
    const status = document.createElement("p");
    const nav = document.createElement("nav");
    const back = document.createElement("a");
    back.href="/media-browser/browser";
    back.textContent="Browse recordings";
    back.style.color="#9cddff";
    nav.style.cssText="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap";
    nav.append(back);
    this.style.cssText="display:block;box-sizing:border-box;padding:20px;background:#101419;color:white;height:100%;overflow:auto";
    this.append(nav,status);
    const garden = /^Garden\/([a-zA-Z0-9_-]+)\/(\d{14})$/.exec(id);
    if (!garden && !/^(Kitchen|Living-Room|Garage)\/event-\d{8}-\d{6}-\d{6}\.mp4$/.test(id)) {
      status.textContent="Invalid recording link.";
      return;
    }
    const room=id.split("/")[0];
    back.href="/media-browser/browser/"+encodeURIComponent("playlist,media-source://"+
      (garden ? "reolink/CAM|"+garden[1]+"|0" : "indoor_video/"+room));
    const video=document.createElement("video");
    const live=document.createElement("button");
    live.textContent="View live";
    live.style.cssText="min-height:46px;padding:0 20px;border:none;border-radius:24px;background:#9cddff;color:#06283b;font:inherit;font-weight:600;cursor:pointer";
    live.onclick=()=>{
      video.pause();
      const entityId = room === "Garage" ? garageCamera(this.ha) : cameras[room];
      if (!entityId) { status.textContent="Garage camera unavailable"; return; }
      this.dispatchEvent(new CustomEvent("hass-more-info",{bubbles:true,composed:true,detail:{entityId}}));
    };
    const today=document.createElement("a");
    today.textContent="Today’s recordings";
    today.href=todayLink(garden,london(new Date()),room);
    today.style.cssText="display:inline-flex;align-items:center;min-height:44px;padding:0 14px;border:1px solid #9cddff;border-radius:24px;color:#9cddff;text-decoration:none";
    today.onclick=()=>{video.pause();today.href=todayLink(garden,london(new Date()),room);};
    nav.append(live,today);
    const title=room.replace("-"," ");
    // HAClip v4 reserves year 0000 for a direct live view after VPN startup.
    if (garden ? garden[2].startsWith("0000") : id.includes("/event-0000")) {
      status.textContent=title;
      requestAnimationFrame(()=>{ if (current() && this.isConnected) live.click(); });
      return;
    }
    status.textContent=title+" · Waiting for the recording…";
    const fail=()=>{status.textContent=title+" · Recording unavailable. Try View live or browse recordings.";};
    try {
      const media=garden ? await this.garden(garden[1],garden[2],current) : await this.local(id,current);
      if (!current()) return;
      if (!media) return fail();
      video.controls=video.autoplay=video.playsInline=true;
      video.style.cssText="width:100%;max-height:75vh";
      video.onerror=fail;
      status.textContent=title;
      this.append(video);
      if (!garden) {video.src=media.url; return;}
      video.muted=true;
      if (video.canPlayType("application/vnd.apple.mpegurl")) {
        video.onloadedmetadata=()=>{video.currentTime=media.offset;};
        video.src=media.url;
      } else {
        const {default:Hls}=await import("/local/hls-1.7.5.js");
        if (!current()) return;
        if (!Hls.isSupported()) return fail();
        this.hls=new Hls({startPosition:media.offset});
        this.hls.on(Hls.Events.ERROR,(_,data)=>{if(data.fatal) fail();});
        this.hls.loadSource(media.url);
        this.hls.attachMedia(video);
      }
    } catch {fail();}
  }
}
customElements.define("security-clip", SecurityClip);
