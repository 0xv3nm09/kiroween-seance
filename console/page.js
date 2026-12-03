/* Shared page wiring: engine detection + honest offline banner. */
(function () {
  "use strict";
  var badges = document.querySelectorAll(".api-badge");
  var banner = document.getElementById("offline-banner");
  /* The probe below 404s on a static host, and the browser logs that 404 itself —
     no JS can suppress it. It is the detection, not a failure: five call sites
     (here, app.js, explorer, graveyard, mausoleum) branch on it to choose the
     seeded snapshot over a live engine. Making it answer 200 would make all five
     believe an engine is running and wire up controls with nothing behind them,
     so the line stays and is explained instead. */
  console.info(
    "%cSeance%c  the api/catalog 404 below is expected: no engine on this host, " +
    "so every page falls back to seed.json — a snapshot of real recorded runs. " +
    "Run `uv run seance serve` to see the same console against a live engine.",
    "font-weight:700;color:#6ee7a0", "color:inherit");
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
