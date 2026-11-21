/* Séance trace drawer — one reusable component (Mandate-style).
   Everything visible on any page opens its own evidence: a slide-in drawer
   with the record behind the claim, an evidence ID, a raw-JSON toggle, and a
   hash deep-link (#trace=<id>). Pure client-side over seed.json + live API —
   identical static or live. */
(function () {
  "use strict";

  var el = null;
  var registry = {};  // evidenceId → payload (this session's openable traces)

  function ensure() {
    if (el) return el;
    el = document.createElement("div");
    el.className = "trace-drawer";
    el.setAttribute("role", "dialog");
    el.setAttribute("aria-modal", "false");
    el.innerHTML =
      '<div class="trace-backdrop"></div>' +
      '<aside class="trace-panel">' +
      '<header class="trace-head"><span class="trace-kicker mono">⤢ trace</span>' +
      '<h3 class="trace-title"></h3>' +
      '<button class="trace-close btn ghost" aria-label="close trace">esc ✕</button></header>' +
      '<div class="trace-meta mono"></div>' +
      '<div class="trace-body"></div>' +
      '<footer class="trace-foot mono"><button class="trace-raw btn ghost">raw JSON</button>' +
      '<span class="trace-eid"></span></footer>' +
      "</aside>";
    document.body.appendChild(el);
    el.querySelector(".trace-close").addEventListener("click", close);
    el.querySelector(".trace-backdrop").addEventListener("click", close);
    el.querySelector(".trace-raw").addEventListener("click", toggleRaw);
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && el.classList.contains("open")) close();
    });
    return el;
  }

  var current = null;

  function render(payload) {
    var body = el.querySelector(".trace-body");
    body.innerHTML = "";
    (payload.sections || []).forEach(function (s) {
      var sec = document.createElement("div");
      sec.className = "trace-section";
      var h = document.createElement("h4");
      h.textContent = s.heading;
      sec.appendChild(h);
      if (s.json !== undefined) {
        var pre = document.createElement("pre");
        pre.className = "codebox trace-json";
        pre.textContent = JSON.stringify(s.json, null, 1);
        sec.appendChild(pre);
      } else if (s.table) {
        var wrap = document.createElement("div");
        wrap.className = "scroll";
        var tbl = document.createElement("table");
        tbl.style.minWidth = "0";
        var thead = document.createElement("thead");
        var trh = document.createElement("tr");
        s.table.columns.forEach(function (c) {
          var th = document.createElement("th");
          th.textContent = c;
          trh.appendChild(th);
        });
        thead.appendChild(trh);
        tbl.appendChild(thead);
        var tb = document.createElement("tbody");
        s.table.rows.forEach(function (row) {
          var tr = document.createElement("tr");
          row.forEach(function (cell) {
            var td = document.createElement("td");
            td.innerHTML = String(cell);
            tr.appendChild(td);
          });
          tb.appendChild(tr);
        });
        tbl.appendChild(tb);
        wrap.appendChild(tbl);
        sec.appendChild(wrap);
      } else {
        var p = document.createElement("p");
        p.innerHTML = s.body || "";
        sec.appendChild(p);
      }
      body.appendChild(sec);
    });
  }

  function toggleRaw() {
    if (!current) return;
    var pre = el.querySelector(".trace-json");
    var foot = el.querySelector(".trace-eid");
    if (pre && pre.dataset.full) {
      pre.textContent = pre.dataset.pretty;
      delete pre.dataset.full;
      foot.textContent = current.evidenceId || "";
      return;
    }
    if (pre) {
      pre.dataset.pretty = pre.textContent;
      pre.dataset.full = "1";
      pre.textContent = JSON.stringify(current.raw || current.payload, null, 1);
      foot.textContent = (current.evidenceId || "") + " · raw record";
    }
  }

  function open(payload) {
    ensure();
    current = payload;
    el.querySelector(".trace-title").textContent = payload.title || "Trace";
    var meta = el.querySelector(".trace-meta");
    meta.textContent = (payload.kicker || "") + (payload.when ? " · " + payload.when : "");
    meta.style.display = payload.kicker || payload.when ? "block" : "none";
    el.querySelector(".trace-eid").textContent = payload.evidenceId || "";
    render(payload);
    if (payload.evidenceId) {
      registry[payload.evidenceId] = payload;
      if (location.hash !== "#trace=" + encodeURIComponent(payload.evidenceId)) {
        history.replaceState(null, "", "#trace=" + encodeURIComponent(payload.evidenceId));
      }
    }
    el.classList.add("open");
    el.querySelector(".trace-panel").focus();
  }

  function close() {
    if (!el) return;
    el.classList.remove("open");
    if (location.hash.indexOf("#trace=") === 0) history.replaceState(null, "", location.pathname + location.search);
  }

  /* open a trace by evidenceId if it was registered this session */
  function openById(id) {
    if (registry[id]) open(registry[id]);
  }

  window.SeanceTrace = { open: open, close: close, openById: openById, registry: registry };
})();
