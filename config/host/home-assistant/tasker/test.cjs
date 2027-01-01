const globals={};
const vm=require("node:vm"), fs=require("node:fs"), assert=require("node:assert/strict");
const code=fs.readFileSync(__dirname+"/HAClip.js","utf8");
for (const tries of [0,3,Infinity,-1]){
  let now=0, ended=0, probes=0;
  const calls=[];
  const par1=tries<0 ? "/wrong" : "/security-clip/Kitchen/event-20270101-163342-852946.mp4";
  const queue=new Map();
  vm.runInNewContext(code,{global:k=>globals[k],setGlobal:(k,v)=>globals[k]=v,par1, Date:{now:()=>now}, flash:()=>{},exit:()=>ended++,
    setTimeout:(fn,ms)=>{queue.set(fn,now+ms);return fn;},clearTimeout:fn=>queue.delete(fn),
    sendIntent:(...args)=>calls.push(args),
    Image:class {set src(url){ if(url.startsWith("http:"))return; if(probes++>=tries)this.onload();else if(probes%2===0)this.onerror();}}
  });
  while(queue.size){const [fn,t]=[...queue].sort((a,b)=>a[1]-b[1])[0]; queue.delete(fn); now=t;fn();assert(now<40000);}
  assert.equal(ended,1);
  assert.equal(calls.filter(a=>a[0]==="com.tailscale.ipn.CONNECT_VPN").length,tries>0?1:0);
  assert.equal(calls.find(a=>a[1]==="activity")?.[5],tries===0||tries===3?"homeassistant://navigate"+par1+"?server=default":undefined);
}
console.log("Connected, delayed, timeout and invalid link tests passed");
const path="/security-clip/Living-Room/event-20270101-163504-545094.mp4";
for (const vars of [{par:[path]}, {par:[encodeURIComponent(path)]}, {local:k=>k==="par1"?path:""}, {par1:path}, {par:[path,"ignored"]}]) {
  let opened;
  vm.runInNewContext(code,{global:k=>globals[k],setGlobal:(k,v)=>globals[k]=v,...vars,flash:assert.fail,exit(){},setTimeout(){},clearTimeout(){},
    sendIntent:(...args)=>{opened=args[5]},Image:class{set src(url){this.onload();}}});
  assert.equal(opened,"homeassistant://navigate"+path+"?server=default");
}
for (const vars of [{}, {par:[]}, {par:["%par1"]}, {par:["%xx"]}, {par:["https://example.com/"]}]) {
  let rejected=false;
  vm.runInNewContext(code,{global:k=>globals[k],setGlobal:(k,v)=>globals[k]=v,...vars,flash(){rejected=true;},exit(){}});
  assert(rejected);
}
console.log("Tasker arrays, local parameters, encoded paths and missing arguments passed");
for(const address of ["192.0.2.10","192.0.2.11"]){
  const calls=[],pending=[];
  let exits=0;
  vm.runInNewContext(code,{global:k=>globals[k],setGlobal:(k,v)=>globals[k]=v,par:[path],flash:assert.fail,exit(){exits++},Date,
    setTimeout(){},clearTimeout(){},sendIntent:(...args)=>calls.push(args),
    Image:class{set src(url){if(url.startsWith("https:"))this.onerror();else if(url.includes(address))pending.push(this.onload);}}
  });
  pending[0]();
  assert.equal(exits,1);
  assert.deepEqual(calls.map(a=>a[1]),["activity"]);
  assert.equal(calls[0][5],"homeassistant://navigate"+path+"?server=default");
}
console.log("Both LAN routes bypass Tailscale even after an immediate tailnet DNS failure");
