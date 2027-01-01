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
vm.runInNewContext(fs.readFileSync("security-clip.js","utf8"),ctx);
panel.hass={callWS:async msg=>{
  if(msg.type==="auth/sign_path")return {path:msg.path};
  if(msg.type==="media_source/browse_media"){
    if (msg.media_content_id.endsWith("/Security/01012027")) return {children:["Kitchen","Living Room"].map(room=>({media_content_id:msg.media_content_id+"/Example House "+room+"-01-163342-163442.mp4"}))};
    assert.equal(msg.media_content_id,"media-source://reolink/DAY|TEST|0|sub|2027|01|01");
    return {children:[{media_content_id:file}]};
  }
  assert.equal(msg.media_content_id,file);
  return {url:"/test.m3u8"};
}};
(async()=>{
  for(const [id,entity] of [["Kitchen","kitchen_video"],["Living-Room","living_video"],["Garden","example_house_garden_fluent"]]){
    location.pathname="/security-clip/"+id+(id==="Garden"?"/TEST/20270101163401":"/event-20270101-163342-852946.mp4");
    await panel.loadClip();
    const [nav,,video]=panel.children;
    assert.ok(video.src);
    const today=vm.runInNewContext("london(new Date())",ctx);
    assert.ok(decodeURIComponent(nav.children[2].href).endsWith(id==="Garden"?today.day:today.folder));
    if(id!=="Garden")assert.equal(decodeURIComponent(video.src),"/media/local/Security/01012027/Example House "+id.replace("-"," ")+"-01-163342-163442.mp4");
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
    const tasker=fs.readFileSync("tasker/HAClip.js","utf8");
    let launched;
    vm.runInNewContext(tasker,{par:[location.pathname],global:()=>'CONNECTION SSID: EXAMPLE_HOME_WIFI',
      sendIntent:(...args)=>launched=args[5],exit(){},flash:assert.fail});
    assert.equal(launched,"homeassistant://navigate"+location.pathname+"?server=default");
    await panel.loadClip();
    assert.equal(live,"camera."+entity);
    assert.equal(panel.children.length,2);
  }
  console.log("All three clip and live targets passed");
})();
