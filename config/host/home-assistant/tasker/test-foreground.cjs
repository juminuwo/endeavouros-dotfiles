const assert=require("node:assert/strict"),vm=require("vm"),exec=require("child_process").execFileSync;
const file=process.argv[2] || __dirname+"/dist/HA_VPN_v4.0.0.prj.xml";
function xpath(query){return exec("xmllint",["--xpath",query,file],{encoding:"utf8"}).trim()}
const action=n=>'/TaskerData/Task[id=752]/Action[@sr="act'+n+'"]';
const code=n=>xpath('string('+action(n)+'/Str[@sr="arg0"])');
assert.equal(xpath('string(/TaskerData/Profile/Event/code)'),'2078');
assert.equal(xpath('string('+action(3)+'/Int[@sr="arg1"]/@val)'),'10');
assert.equal(code(1),'com.tailscale.ipn.CONNECT_VPN');
assert.equal(code(5),'com.tailscale.ipn.DISCONNECT_VPN');
const scripts=Object.fromEntries([0,2,4,6].map(n=>[n,code(n)]));
let vars={},now=100;
const HA="io.homeassistant.companion.android";
function run(n,locals,network=""){
 const t=new Set();
 vm.runInNewContext(scripts[n],{...locals,local:k=>locals[k],setLocal:(k,v)=>locals[k]=v,global:k=>vars[k],setGlobal:(k,v)=>vars[k]=v,
 Date:{now:()=>++now},flash(){},exit(){},setTimeout:f=>{t.add(f);return f},clearTimeout:f=>t.delete(f),
 Image:class{set src(s){if(network && s.startsWith(network))this.onload()}}});
 for(const f of t)f();
 return locals;
}
function open(net){return run(0,{app_package:HA},net)}
function leave(){return run(0,{app_package:"android.launcher"})}
assert.equal(leave().haleave,undefined);
const direct=open();assert.equal(direct.haconnect,"yes");run(2,direct);
const early=leave();assert.ok(early.haleave);
open("https:");assert.equal(run(4,early).hastop,undefined);
const later=leave();assert.equal(run(4,early).hastop,undefined);assert.equal(run(4,later).hastop,"yes");run(6,later);
assert.equal(open("http:").haconnect,undefined);assert.equal(run(4,leave()).hastop,undefined);
assert.equal(open("https:").haconnect,undefined);assert.equal(run(4,leave()).hastop,undefined);
vars.HAStartedVPN=1;
assert.equal(open("https:").haconnect,undefined);assert.equal(run(4,leave()).hastop,"yes");
console.log("Exported action checks passed: direct, app return, stale timer, LAN, manual VPN, clip handoff");
assert.equal(xpath("count(/TaskerData/Profile)"),"1");
assert.equal(xpath("string(/TaskerData/Profile/mid0)"),"752");
assert.equal(xpath("count(/TaskerData/Profile/Event/Bundle[@sr='arg0'])"),"1");
assert.equal(xpath("count(/TaskerData/Profile/Event/Str[@sr='arg1' and not(text())])"),"1");
assert.equal(xpath("count(/TaskerData/Task[id=752]/Action)"),"7");
if(file.endsWith(".prj.xml")) {
  assert.equal(xpath("string(/TaskerData/Project/pids)"),"751");
  assert.equal(xpath("string(/TaskerData/Project/tids)"),"752,742");
  assert.equal(xpath("string(/TaskerData/Task[id=742]/nme)"),"HAClip");
  assert.equal(xpath("string(/TaskerData/Task[id=742]/Action/Str[@sr='arg0'])"),
    require("fs").readFileSync(__dirname+"/HAClip.js","utf8").trim());
} else {
  assert.equal(xpath("count(/TaskerData/Task)"),"1");
}
