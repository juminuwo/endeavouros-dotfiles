// Generate a private staging tree without modifying HA or the public examples.
const fs = require("node:fs");
const path = require("node:path");
const {execFileSync} = require("node:child_process");
const base = path.join(require("node:os").homedir(),"services/home-assistant");
const example = require("./site.example.json");
const site = JSON.parse(fs.readFileSync(process.argv[2] || path.join(base,"site.json"),"utf8"));
const out = path.resolve(process.argv[3] || path.join(base,"rendered"));
if (out === __dirname || out.startsWith(__dirname + path.sep)) throw Error("Render outside the checkout");
const rules = {
  cameraPrefix: /^[\w -]+$/, entityPrefix: /^[a-z0-9_]+$/, phone: /^[a-z0-9_]+$/,
  ssid: /^[\w -]+$/, wired: /^[\d.]+$/, wireless: /^[\d.]+$/, hostname: /^[a-zA-Z0-9.-]+$/
};
for(const key of Object.keys(example)){
  if(typeof site[key]!=="string" || !rules[key].test(site[key])) throw Error("Invalid site setting: "+key);
}
process.umask(0o077);
const names = Object.keys(example);
const pattern = new RegExp(Object.values(example).map(v=>v.replaceAll(".", "\\.")).join("|"),"g");
const files = ["camera-profile.yaml","video-automation.yaml","video-config.yaml","security-clip.js","camera-index.js","home-overview.js","test-clip.cjs",
  "tasker/HAClip.js","tasker/foreground.js","tasker/build.cjs","tasker/test.cjs","tasker/test-foreground.cjs",
  ...fs.readdirSync(path.join(__dirname,"custom_components/indoor_video"))
    .filter(f=>/\.(py|json|yaml)$/.test(f)).map(f=>"custom_components/indoor_video/"+f)];
for (const file of files) {
  const target = path.join(out,file);
  fs.mkdirSync(path.dirname(target),{recursive:true});
  const text = fs.readFileSync(path.join(__dirname,file),"utf8");
  fs.writeFileSync(target,text.replace(pattern,v=>site[names.find(k=>example[k]===v)]));
}
execFileSync(process.execPath,[path.join(out,"tasker/build.cjs")]);
console.log("Rendered",out);
