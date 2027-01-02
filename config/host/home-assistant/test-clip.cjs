const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
class Element extends EventTarget {
  constructor(){ super(); this.style={}; this.children=[]; }
  append(...nodes){this.children.push(...nodes);}
  replaceChildren(){this.children=[];}
  click(){this.onclick();}
  pause(){this.paused=true;}
  canPlayType(){return "maybe";}
}
let panel;
const location={};
const file="media-source://reolink/FILE|TEST|0|sub|example|20270101163356|20270101163435";
const ctx={HTMLElement:Element, customElements:{define:(_,P)=>panel=new P()},
  requestAnimationFrame:fn=>fn(),location,Intl,document:{createElement:()=>new Element()},CustomEvent,
  fetch:async()=>({ok:true})};
vm.runInNewContext(fs.readFileSync(__dirname + "/security-clip.js","utf8"),ctx);
panel.hass={states:{"camera.garage_example_house_garage_inside_profile_1":{state:"idle"}},callWS:async msg=>{
  if(msg.type==="auth/sign_path")return {path:msg.path};
  if(msg.type==="media_source/browse_media"){
    if (msg.media_content_id.endsWith("/Security/01012027")) return {children:["Kitchen","Living Room","Garage Inside"].map(room=>({media_content_id:msg.media_content_id+"/Example House "+room+"-01-163342-163442.mp4"}))};
    assert.equal(msg.media_content_id,"media-source://reolink/DAY|TEST|0|sub|2027|01|01");
    return {children:[{media_content_id:file}]};
  }
  assert.equal(msg.media_content_id,file);
  return {url:"/test.m3u8"};
}};
(async()=>{
  for(const [id,entity] of [["Kitchen","kitchen_video"],["Living-Room","living_video"],["Garden","example_house_garden_fluent"],["Garage","garage_example_house_garage_inside_profile_1"]]){
    location.pathname="/security-clip/"+id+(id==="Garden"?"/TEST/20270101163401":"/event-20270101-163342-852946.mp4");
    if (id==="Garage") location.pathname="/security-clip/Garden/GarageInside/20270101163342";
    await panel.loadClip();
    const [nav,,video]=panel.children;
    assert.ok(video.src);
    const today=vm.runInNewContext("london(new Date())",ctx);
    assert.ok(decodeURIComponent(nav.children[2].href).endsWith(id==="Garden"?today.day:today.folder));
    if(id!=="Garden")assert.equal(decodeURIComponent(video.src),"/media/local/Security/01012027/Example House "+(id==="Garage"?"Garage Inside":id.replace("-"," "))+"-01-163342-163442.mp4");
    if(id==="Garden"){video.onloadedmetadata();assert.equal(video.currentTime,2);}
    let live;
    panel.addEventListener("hass-more-info",e=>live=e.detail.entityId,{once:true});
    nav.children[1].onclick();
    assert.ok(video.paused);
    assert.equal(live,"camera."+entity);
    live=null;
    panel.isConnected=true;
    panel.addEventListener("hass-more-info",e=>live=e.detail.entityId,{once:true});
    location.pathname=location.pathname.replace("2027","0000");
    const tasker=fs.readFileSync(__dirname + "/tasker/HAClip.js","utf8");
    let launched;
    vm.runInNewContext(tasker,{par:[location.pathname],global:()=>'CONNECTION SSID: EXAMPLE_HOME_WIFI',
      sendIntent:(...args)=>launched=args[5],exit(){},flash:assert.fail});
    assert.equal(launched,"homeassistant://navigate"+location.pathname+"?server=default");
    await panel.loadClip();
    assert.equal(live,"camera."+entity);
    assert.equal(panel.children.length,2);
  }
  console.log("All four clip and live targets passed");
})();

{
  const index = {HTMLElement: Element, customElements: {define() {}}};
  vm.runInNewContext(fs.readFileSync(__dirname + "/camera-index.js", "utf8"), index);
  for (const room of ["Kitchen", "Living Room", "Doorbell", "Garden", "Garage"]) {
    const id = "media-source://reolink/CAM|TEST|0";
    const url = index.archive(room, [{title:"Test " + room, media_content_id:id}]);
    const expected = ["Garden","Doorbell"].includes(room) ? id :
      "media-source://indoor_video/" + room.replace(" ", "-");
    assert.equal(decodeURIComponent(url), "/media-browser/browser/playlist," + expected);
  }
  const old = "camera.garage_example_house_garage_inside_profile_1";
  const fresh = "camera.garage_example_house_garage_inside_happytimesoft_ipcamera_profile_1_2";
  const states = {[old]:{state:"unavailable"}, "camera.garden":{state:"idle"}, [fresh]:{state:"idle"}};
  assert.equal(index.garageCamera({states}), fresh);
  const entities = {[old]:{device_id:"garage"},[fresh]:{device_id:"other"}};
  assert.equal(index.garageCamera({states,entities}), undefined);
  entities[fresh].device_id = "garage";
  assert.equal(index.garageCamera({states,entities}), fresh);
  console.log("Camera archives and SD resolution pickers passed");
}
