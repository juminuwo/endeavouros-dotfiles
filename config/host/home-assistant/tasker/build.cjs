const fs=require("fs"), path=require("path");
const guard=(name,value="yes")=>`<ConditionList sr="if"><Condition sr="c0" ve="3"><lhs>%${name}</lhs><op>2</op><rhs>${value}</rhs></Condition></ConditionList>`;
const action=(n,code,args,cond="")=>`<Action sr="act${n}" ve="7"><code>${code}</code>${args}${cond}</Action>`;
const js=(n,s,cond="")=>action(n,129,`<Str sr="arg0" ve="3">${s.replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;")}</Str><Str sr="arg1" ve="3"/><Int sr="arg2" val="0"/><Int sr="arg3" val="8"/>`,cond);
function intent(n,name,cond) {
  const receiver = "com.tailscale.ipn";
  const args = [receiver+"."+name.toUpperCase()+"_VPN", 0, "", "", "", "", "", receiver, receiver+".IPNReceiver", 0];
  return action(n,877,args.map((v,i)=> typeof v==="number" ? `<Int sr="arg${i}" val="${v}"/>` : `<Str sr="arg${i}" ve="3">${v}</Str>`).join(""),cond);
}
const wait=action(3,30,[0,10,0,0,0].map((v,i)=>`<Int sr="arg${i}" val="${v}"/>`).join(""),guard("haleave","ha*"));
const exitCheck=`
if (String(global("HASessionKey")) === String(local("haleave")) && String(global("HAInFront")) === "0") {
  if (String(global("HAStartedVPN")) !== "1") flash("HA: no automatic VPN recorded");
  else if (String(global("TRUN")).indexOf(",HAClip,") >= 0) flash("HA: clip opening");
  else setLocal("hastop","yes");
}
exit();`;
const actions=[
 js(0,fs.readFileSync(__dirname+"/foreground.js","utf8")),
 intent(1,"Connect",guard("haconnect")),
 js(2,'setGlobal("HAStartedVPN","1"); flash("HA: connect requested"); exit();',guard("haconnect")),
 wait,js(4,exitCheck,guard("haleave","ha*")),
 intent(5,"Disconnect",guard("hastop")),
 js(6,'setGlobal("HAStartedVPN","0"); flash("HA: disconnect requested"); exit();',guard("hastop"))
];

// Fixed metadata makes fresh builds byte-identical across devices.
const version="4.0.0", created=1798825501403;
const out=path.resolve(process.argv[2] || path.join(__dirname,"dist"));
const metadata=id=>`<cdate>${created}</cdate><edate>${created}</edate><id>${id}</id>`;
const profile=`<Profile sr="prof751" ve="2">
<cdate>${created}</cdate><edate>${created}</edate><flags>8</flags><id>751</id>
<mid0>752</mid0><nme>HA Foreground</nme>
<Event sr="con0" ve="2">
<code>2078</code><pri>0</pri>
<Bundle sr="arg0"><Vals sr="val">
<net.dinglisch.android.tasker.RELEVANT_VARIABLES>&lt;StringArray sr=""&gt;&lt;_array_net.dinglisch.android.tasker.RELEVANT_VARIABLES0&gt;%app_package
Package
Foreground application package&lt;/_array_net.dinglisch.android.tasker.RELEVANT_VARIABLES0&gt;&lt;/StringArray&gt;</net.dinglisch.android.tasker.RELEVANT_VARIABLES>
<net.dinglisch.android.tasker.RELEVANT_VARIABLES-type>[Ljava.lang.String;</net.dinglisch.android.tasker.RELEVANT_VARIABLES-type>
</Vals></Bundle>
<Str sr="arg1" ve="3"/>
</Event></Profile>`;
const entry=`<Task sr="task752">${metadata(752)}<nme>HA Foreground Change</nme><pri>100</pri><rty>2</rty>${actions.join("")}</Task>`;
const clipAction=js(0,fs.readFileSync(path.join(__dirname,"HAClip.js"),"utf8")).replace('sr="arg3" val="8"', 'sr="arg3" val="40"');
const clip=`<Task sr="task742">${metadata(742)}<nme>HAClip</nme><pri>10</pri>${clipAction}</Task>`;
const project=`<Project sr="proj0" ve="2"><cdate>${created}</cdate><name>HA VPN</name><pids>751</pids><tids>752,742</tids></Project>`;
function save(suffix,content){
  const input=`<TaskerData sr="" dvi="1" tv="6.7.9">${content}</TaskerData>`;
  const xml=require("node:child_process").execFileSync("xmllint",["--format","-"],{
    input,encoding:"utf8",env:{...process.env,XMLLINT_INDENT:"\t"}
  }).replace(/^<\?xml[^>]*>\n/,"");
  fs.writeFileSync(path.join(out,"HA_VPN_v"+version+"."+suffix+".xml"),xml);
}
fs.mkdirSync(out,{recursive:true});
save("prj",profile+project+entry+clip);
save("prf",profile+entry);
