/* Shared page wiring: engine detection + honest offline banner. */
(function () {
  "use strict";
  var badges = document.querySelectorAll(".api-badge");
  var banner = document.getElementById("offline-banner");
  fetch("api/catalog")
    .then(function (r) { return r.ok ? r.json() : Promise.reject(r.status); })
    .then(function () {
      badges.forEach(function (b) { b.textContent = "engine live"; b.className = "api-badge live"; });
    })
    .catch(function () {
      badges.forEach(function (b) { b.textContent = "static snapshot"; b.className = "api-badge off"; });
      if (banner) banner.classList.add("on");
    });
})();
