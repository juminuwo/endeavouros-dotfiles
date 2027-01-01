// Tasker JavaScriptlet. Auto Exit off, timeout 40 seconds.
(function (route) {
  if (typeof route !== "string" || !route || route === "%par1") {
    flash("HAClip: no clip parameter received. Use the notification button.");
    exit();
    return;
  }
  try { route = decodeURIComponent(route.trim()); } catch (_) { route = ""; }
  var valid = /^\/security-clip\/(?:(Kitchen|Living-Room)\/event-\d{8}-\d{6}-\d{6}\.mp4|Garden\/[A-Za-z0-9_-]{1,64}\/\d{14})$/;
  if (!valid.test(route)) {
    flash("HAClip: invalid clip path. Check the notification link.");
    exit();
    return;
  }
  var owner = "HAStartedVPN";
  function active() {
    return String(global("HAInFront")) === "1";
  }
  function releaseIfUnused() {
    if (requested && !active() && String(global(owner)) === "1") {
      sendIntent("com.tailscale.ipn.DISCONNECT_VPN", "receiver", "com.tailscale.ipn", "com.tailscale.ipn.IPNReceiver");
      setGlobal(owner, "0");
    }
  }
  var base = "https://ha.example.invalid:8443/static/icons/favicon-192x192.png";
  // No clip identifiers or credentials are sent during these probes.
  var lan = ["192.0.2.10", "192.0.2.11"];
  var deadline = Date.now() + 30000;
  var requested = false;
  var done = false;
  var pending = [];
  function openClip() {
    if (done) return;
    done = true;
    pending.forEach(function (img) { img.onload = img.onerror = null; });
    var launched = sendIntent("android.intent.action.VIEW", "activity",
        "io.homeassistant.companion.android", undefined, "none",
        "homeassistant://navigate" + route + "?server=default");
    if (launched === false) { releaseIfUnused(); flash("Could not open the Home Assistant app."); }
    exit();
  }
  function check() {
    if (done) return;
    var img = new Image();
    var timer = setTimeout(failed, requested ? 2500 : 1800);
    pending = [img];
    function clear() {
      clearTimeout(timer);
      pending.forEach(function (probe) { probe.onload = probe.onerror = null; });
    }
    function failed() {
      clear();
      if (done) return;
      if (Date.now() >= deadline) {
        releaseIfUnused();
        flash("Home Assistant is unreachable. Check Tailscale and retry the clip.");
        exit();
        return;
      }
      if (!requested) {
        requested = true;
        flash("Connecting to Home Assistant…");
        var sent = sendIntent("com.tailscale.ipn.CONNECT_VPN", "receiver", "com.tailscale.ipn",
                   "com.tailscale.ipn.IPNReceiver");
        if (sent !== false) setGlobal(owner, "1");
      }
      setTimeout(check, 600);
    }
    img.onload = function () { clear(); openClip(); };
    // A fast DNS failure on the tailnet must not preempt the LAN probes.
    if (!requested) {
      lan.forEach(function (address) {
        if (done) return;
        var localIcon = new Image();
        pending.push(localIcon);
        localIcon.onload = function () { clear(); openClip(); };
        localIcon.src = "http://" + address + ":8123/static/icons/favicon-192x192.png?check=" + Date.now();
      });
      img.onerror = function () {};
    } else {
      img.onerror = failed;
    }
    if (!done) img.src = base + "?check=" + Date.now();
  }
  // Only match connected network details, never a scan of nearby networks.
  var wifi = String(global("WIFII") || "");
  if (/CONNECTION/i.test(wifi) && /SSID:\s*"?EXAMPLE_HOME_WIFI"?(?:\s|$)/i.test(wifi)) openClip();
  else check();
})(typeof par !== "undefined" && par && typeof par[0] === "string" ? par[0] :
   typeof par1 === "string" ? par1 :
   typeof local === "function" ? local("par1") : "");
