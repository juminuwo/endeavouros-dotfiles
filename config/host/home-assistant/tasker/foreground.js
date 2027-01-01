// Tasker App Changed. Never store the names of other foreground apps.
(function () {
  var pkg = typeof app_package === "string" ? app_package : local("app_package");
  if (!pkg || pkg === "%app_package") {
    if (String(global("HAEventWarn")) !== "1") {
      flash("HA: App Changed missing package");
      setGlobal("HAEventWarn","1");
    }
    exit();
    return;
  }
  if (pkg !== "io.homeassistant.companion.android") {
    if (String(global("HAInFront")) === "1") {
      setGlobal("HAInFront","0");
      setLocal("haleave", String(global("HASessionKey")));
    }
    exit();
    return;
  }
  if (String(global("HAInFront")) === "1") { exit(); return; }
  var key = "ha" + Date.now();
  setGlobal("HASessionKey", key);
  setGlobal("HAInFront", "1");
  flash("HA detected");
  var wifi = String(global("WIFII") || "");
  if (/CONNECTION/i.test(wifi) && /SSID:\s*"?EXAMPLE_HOME_WIFI"?(?:\s|$)/i.test(wifi)) {
    exit();
    return;
  }
  var probes = [], finished = false;
  var timer = setTimeout(function () { finish(true); }, 1800);
  function finish(connect) {
    if (finished) return;
    finished = true;
    clearTimeout(timer);
    probes.forEach(function (img) { img.onload = null; });
    if (connect && String(global("HASessionKey")) === key && String(global("HAInFront")) === "1") {
      setLocal("haconnect", "yes");
    }
    exit();
  }
  ["http://192.0.2.10:8123","http://192.0.2.11:8123","https://ha.example.invalid:8443"].forEach(function (base) {
    if (finished) return;
    var img = new Image();
    probes.push(img);
    img.onload = function () { finish(false); };
    img.src = base + "/static/icons/favicon-192x192.png?check=" + Date.now();
  });
})();
