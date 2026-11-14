/* Shared page wiring: engine detection + honest offline banner. */
(function () {
  "use strict";
  var badge = document.getElementById("api-badge");
  var banner = document.getElementById("offline-banner");
  fetch("/api/catalog")
    .then(function (r) { return r.ok ? r.json() : Promise.reject(r.status); })
    .then(function () {
      if (badge) { badge.textContent = "engine live"; badge.className = "api-badge live"; }
    })
    .catch(function () {
      if (badge) { badge.textContent = "static snapshot"; badge.className = "api-badge off"; }
      if (banner) banner.classList.add("on");
    });
})();
