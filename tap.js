// Free tap counting with GoatCounter (no cookies, free for non-commercial sites).
// Off until GC_CODE is set to the site code from https://www.goatcounter.com (e.g. "realgroceries").
// Counts page views plus every element with data-tap="name" as an event; window.rgTap("name") counts one by hand.
(function () {
  var GC_CODE = "realgroceries";
  var queue = [];
  window.rgTap = function (name) {
    if (!name) return;
    if (window.goatcounter && window.goatcounter.count) {
      window.goatcounter.count({ path: "tap-" + name, title: name, event: true });
    } else { queue.push(name); }
  };
  document.addEventListener("click", function (e) {
    var el = e.target.closest && e.target.closest("[data-tap]");
    if (el) window.rgTap(el.getAttribute("data-tap"));
  }, true);
  if (!GC_CODE) return;
  var s = document.createElement("script");
  s.async = true;
  s.src = "https://gc.zgo.at/count.js";
  s.setAttribute("data-goatcounter", "https://" + GC_CODE + ".goatcounter.com/count");
  s.onload = function () { var q = queue; queue = []; setTimeout(function () { q.forEach(window.rgTap); }, 300); };
  document.head.appendChild(s);
})();
