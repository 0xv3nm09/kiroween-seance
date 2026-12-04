/* Séance — Resurrection Console wiring. No framework, no build step. */
(function () {
  "use strict";

  var $ = function (id) { return document.getElementById(id); };
  var currentRun = null;
  var runs = [];
  var staticMode = false;  // no live engine → seeded snapshots (real captured runs)

  /* ---------- tabs (arrow-key nav per design system) ---------- */
  var tabs = [].slice.call(document.querySelectorAll('[role="tab"]'));
  var BAND_TITLES = {
    "t-grave": "The Graveyard",
    "t-seance": "The Séance",
    "t-autopsy": "Autopsy — the proof surface",
    "t-map": "Graveyard Map",
  };
  function selTab(tab) {
    tabs.forEach(function (t) {
      var on = t === tab;
      t.setAttribute("aria-selected", on ? "true" : "false");
      t.tabIndex = on ? 0 : -1;
      document.getElementById(t.getAttribute("aria-controls")).hidden = !on;
    });
    var title = BAND_TITLES[tab.id];
    if (title) document.getElementById("band-title").textContent = title;
  }
  tabs.forEach(function (t, i) {
    t.addEventListener("click", function () { selTab(t); });
    t.addEventListener("keydown", function (e) {
      var j = null;
      if (e.key === "ArrowRight") j = (i + 1) % tabs.length;
      if (e.key === "ArrowLeft") j = (i - 1 + tabs.length) % tabs.length;
      if (j !== null) { e.preventDefault(); tabs[j].focus(); selTab(tabs[j]); }
    });
  });

  /* ---------- stats + graveyard ---------- */
  function fmt(n) {
    if (n >= 1e6) return (n / 1e6).toFixed(1) + "M";
    if (n >= 1e3) return (n / 1e3).toFixed(n >= 1e5 ? 0 : 1) + "k";
    return String(n);
  }

  function renderStats(catalog, runList) {
    var revived = runList.filter(function (r) {
      return r.result && r.result.status === "safe-to-fork";
    }).length;
    var refused = runList.filter(function (r) {
      return r.result && r.result.status === "refused";
    }).length;
    var needsChanges = runList.filter(function (r) {
      return r.result && r.result.status === "needs-changes";
    }).length;
    var inconclusive = runList.filter(function (r) {
      return r.result && r.result.status === "inconclusive";
    }).length;
    var declined = runList.filter(function (r) {
      return r.result && r.result.status === "declined";
    }).length;
    var honest = needsChanges + inconclusive;
    var dependents = catalog.reduce(function (acc, c) {
      return acc + (c.vendored ? c.dependents : 0);
    }, 0);
    var top = catalog[0] || { blast_radius: 0, name: "—" };
    $("stats").innerHTML =
      stat("Top blast radius", fmt(top.blast_radius || 0),
        "▲ " + top.name + " — ranked first", "hero") +
      stat("Corpses on the slab", String(catalog.length),
        catalog.filter(function (c) { return c.vendored; }).length + " vendored + harnesses", "neu") +
      stat("Proof-carrying revivals", String(revived),
        refused + " imposter" + (refused === 1 ? "" : "s") + " refused · " + declined +
        " consent decline" + (declined === 1 ? "" : "s"), refused ? "crit" : "up") +
      stat("Honest refusals", String(honest),
        needsChanges + " needs-changes · " + inconclusive +
        " inconclusive — real outcomes, never guesses", honest ? "warn" : "up") +
      stat("Dependents shielded", fmt(dependents),
        "projects still importing the dead", "warn");
  }
  function stat(k, v, s, cls) {
    return '<div class="stat ' + (cls === "hero" ? "hero" : "") + '"><p class="k">' + k +
      '</p><p class="v tnum">' + v + '</p><p class="s ' + cls + '">' + s + "</p></div>";
  }

  function renderGraves(catalog) {
    $("graves").innerHTML = catalog.map(function (c) {
      var badge = c.mal
        ? '<span class="pill mal">⚑ MAL — refused on sight</span>'
        : c.vendored
          ? '<span class="pill seance">● vendored · séance ready</span>'
          : '<span class="pill watch">watching · fixture only</span>';
      return '<article class="grave ' + (c.vendored && !c.mal ? "clickable" : "") +
        '" data-name="' + c.name + '" data-eco="' + c.ecosystem + '">' +
        '<div class="top"><span class="nm">' + c.name + '</span><span class="eco">' + c.ecosystem + "</span></div>" +
        '<div class="meta">' +
        cell("Blast radius", fmt(c.blast_radius)) +
        cell("Dependents", fmt(c.dependents)) +
        cell("Open CVEs", String(c.open_cves), c.open_cves > 0) +
        cell("Dead for", c.months_dead + " mo") +
        "</div>" + badge + "</article>";
    }).join("");
    [].slice.call(document.querySelectorAll(".grave.clickable")).forEach(function (el) {
      el.addEventListener("click", function () {
        $("f-name").value = el.getAttribute("data-name");
        $("f-eco").value = el.getAttribute("data-eco");
        selTab(tabs[1]); tabs[1].focus();
        $("b-revive").focus();
      });
    });
  }
  function cell(lab, val, ember) {
    return '<div><span class="lab">' + lab + '</span><span class="mono"' +
      (ember ? ' style="color:var(--ember)"' : "") + ">" + val + "</span></div>";
  }

  /* ---------- séance ---------- */
  $("b-revive").addEventListener("click", function () {
    var name = $("f-name").value.trim();
    if (!name) { $("f-name").focus(); return; }
    startRun(name, $("f-eco").value, parseInt($("f-ex").value, 10) || 48);
  });
  $("f-name").addEventListener("keydown", function (e) {
    if (e.key === "Enter") $("b-revive").click();
  });

  function startRun(name, eco, examples) {
    if (staticMode) {
      feedLine("console", "this page is a static snapshot — start a live séance locally: uv run seance serve", "error-line");
      return;
    }
    feedLine("control-plane", "opening a séance for " + eco + ":" + name + " …", "state");
    fetch("api/revive", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      // empty select = auto-detect from the graveyard (the cold open must not
      // depend on a picker either — same rule as the CLI)
      body: JSON.stringify({ name: name, ecosystem: eco || null, examples: examples }),
    }).then(function (r) {
      if (!r.ok) {
        return r.json().catch(function () { return { detail: "HTTP " + r.status }; })
          .then(function (body) { throw new Error(JSON.stringify(body.detail || body)); });
      }
      return r.json();
    }).then(function (data) {
      currentRun = data.run_id;
      $("consent").classList.remove("on");
    }).catch(function (err) {
      currentRun = null;
      feedLine("console", "could not open the séance: " + err.message +
        " — is the engine running? (uv run seance serve)", "error-line");
    });
  }

  function feedLine(seat, msg, cls) {
    var feed = $("feed");
    if (feed.firstChild && feed.firstChild.textContent && feed.firstChild.textContent.indexOf("idle") >= 0) {
      feed.textContent = "";
    }
    var div = document.createElement("div");
    var t = new Date().toTimeString().slice(0, 8);
    div.innerHTML = '<span class="t">' + t + '</span> <span class="seat">[' + seat + "]</span> " +
      '<span class="' + (cls || "") + '">' + escapeHtml(msg) + "</span>";
    feed.appendChild(div);
    feed.scrollTop = feed.scrollHeight;
  }
  function escapeHtml(s) {
    return String(s).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }

  /* ---------- consent (FR-10) ---------- */
  $("b-approve").addEventListener("click", function () { answerConsent(true); });
  $("b-decline").addEventListener("click", function () { answerConsent(false); });
  function answerConsent(approved) {
    if (!currentRun || staticMode) return;
    fetch("api/runs/" + currentRun + "/consent", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ approved: approved }),
    });
    $("consent").classList.remove("on");
  }
  function showConsent(snapshot) {
    var sc = snapshot.result && snapshot.result.scorecards
      ? snapshot.result : null;
    $("consent").classList.add("on");
    $("consent-msg").textContent =
      "Survivor found. Approving opens the evidence PR on the fork; declining ships nothing. " +
      "The verdict is already computed by the gate — your consent is about the external write (FR-10).";
  }

  /* ---------- SSE ---------- */
  function listen() {
    if (staticMode) return;  // no engine → no stream; snapshots are on the page
    var es = new EventSource("api/events");
    es.onmessage = function (e) {
      var ev = JSON.parse(e.data);
      if (currentRun && ev.run_id !== currentRun) return;
      feedLine(ev.seat, ev.message, ev.kind === "crew.state" ? "state" : "");
      if (ev.kind === "gate.survivor" || (ev.kind === "crew.state" && ev.data && ev.data.state === "Consent")) {
        pollOnce();
      }
      if (ev.kind === "crew.state" && ev.data &&
          (ev.data.state === "Done" || ev.data.state === "Shelve")) {
        pollOnce(); refreshRuns();
      }
      if (ev.kind === "crew.state" && ev.data &&
          (ev.data.state === "Refuse" || ev.data.state === "Reject" || ev.data.state === "Unavailable")) {
        pollOnce(); refreshRuns();
      }
    };
    es.onerror = function () { /* EventSource auto-reconnects */ };
  }

  /* ---------- runs + autopsy ---------- */
  function pollOnce() {
    if (!currentRun) return;
    if (staticMode) {
      var snap = runs.filter(function (r) { return r.run_id === currentRun; })[0];
      if (snap) renderAutopsy(snap);
      return;
    }
    fetch("api/runs/" + currentRun).then(function (r) { return r.json(); })
      .catch(function () { feedLine("console", "lost contact with the engine — results unavailable", "error-line"); })
      .then(function (snap) {
        if (!snap) return;
        if (snap.consent_pending) showConsent(snap);
        renderAutopsy(snap);
      });
  }
  function refreshRuns() {
    if (staticMode) { renderRunsFrom(runs); return; }  // seeded snapshots, no engine
    fetch("api/runs").then(function (r) { return r.json(); }).then(function (list) {
      renderRunsFrom(list);
      renderStats(window.__catalog || [], runs);
    }).catch(function () { renderRunsFrom(runs); });
  }
  function renderRunsFrom(list) {
    if (!Array.isArray(list)) return;
    runs = list;
    $("runlist").innerHTML = list.length
      ? list.map(function (r) {
          var status = r.result ? r.result.status : r.state;
          return '<button class="runchip" data-run="' + r.run_id + '" aria-pressed="' +
            (r.run_id === currentRun) + '">' + r.run_id + " · " + status + "</button>";
        }).join("")
      : '<span class="mono" style="font-size:.7rem;color:var(--faint)">no séances yet</span>';
    [].slice.call(document.querySelectorAll(".runchip")).forEach(function (chip) {
      chip.addEventListener("click", function () {
        currentRun = chip.getAttribute("data-run");
        pollOnce();
        if (!staticMode) refreshRuns();
      });
    });
    var snap = list.filter(function (r) { return r.run_id === currentRun; })[0];
    if (snap) renderAutopsy(snap);
  }

  /* ---------- consent (FR-10) ---------- */
  $("b-approve").addEventListener("click", function () { answerConsent(true); });
  $("b-decline").addEventListener("click", function () { answerConsent(false); });
  function answerConsent(approved) {
    if (!currentRun || staticMode) return;
    fetch("api/runs/" + currentRun + "/consent", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ approved: approved }),
    });
    $("consent").classList.remove("on");
  }
  function showConsent(snapshot) {
    var sc = snapshot.result && snapshot.result.scorecards
      ? snapshot.result : null;
    $("consent").classList.add("on");
    $("consent-msg").textContent =
      "Survivor found. Approving opens the evidence PR on the fork; declining ships nothing. " +
      "The verdict is already computed by the gate — your consent is about the external write (FR-10).";
  }

  /* ---------- SSE ---------- */
  function listen() {
    if (staticMode) return;  // no engine → no stream; snapshots are on the page
    var es = new EventSource("api/events");
    es.onmessage = function (e) {
      var ev = JSON.parse(e.data);
      if (currentRun && ev.run_id !== currentRun) return;
      feedLine(ev.seat, ev.message, ev.kind === "crew.state" ? "state" : "");
      if (ev.kind === "gate.survivor" || (ev.kind === "crew.state" && ev.data && ev.data.state === "Consent")) {
        pollOnce();
      }
      if (ev.kind === "crew.state" && ev.data &&
          (ev.data.state === "Done" || ev.data.state === "Shelve")) {
        pollOnce(); refreshRuns();
      }
      if (ev.kind === "crew.state" && ev.data &&
          (ev.data.state === "Refuse" || ev.data.state === "Reject" || ev.data.state === "Unavailable")) {
        pollOnce(); refreshRuns();
      }
    };
    es.onerror = function () { /* EventSource auto-reconnects */ };
  }

  /* ---------- runs + autopsy ---------- */
  function pollOnce() {
    if (!currentRun) return;
    if (staticMode) {
      var snap = runs.filter(function (r) { return r.run_id === currentRun; })[0];
      if (snap) renderAutopsy(snap);
      return;
    }
    fetch("api/runs/" + currentRun).then(function (r) { return r.json(); })
      .catch(function () { feedLine("console", "lost contact with the engine — results unavailable", "error-line"); })
      .then(function (snap) {
        if (!snap) return;
        if (snap.consent_pending) showConsent(snap);
        renderAutopsy(snap);
      });
  }
  function renderAutopsy(snap) {
    if (!snap || !snap.result) { return; }
    var result = snap.result;
    // terminal states with no candidates (refused / rejected / unavailable /
    // declined) get an honest explanation card — never a blank proof surface
    if (!snap.scorecards || !snap.scorecards.length) {
      var state = result.status;
      var refused = state === "refused";
      var head = refused ? "Malware autopsy — refusal record"
        : state === "rejected" ? "Intake refusal"
        : state === "unavailable" ? "Dependency-down — the pipeline paused"
        : state === "declined" ? "Consent declined — nothing shipped"
        : "Séance closed — " + state;
      var colour = refused ? "var(--blood)" : state === "unavailable" ? "var(--gold)" : "var(--muted)";
      $("autopsy-body").innerHTML =
        '<div class="card"><h3 class="sub">' + head + ' <span class="tag">' + escapeHtml(snap.target || "") +
        '</span></h3><p class="sub-note">run status: <span class="mono">' + escapeHtml(state) + "</span>" +
        (result.verdict ? ' · gate verdict: <span class="mono">' + escapeHtml(result.verdict) + "</span>" : "") +
        '</p><div class="gate" style="border-color:' + colour + ';background:rgba(0,0,0,.15)"><h4 style="color:' +
        colour + '">' + (refused ? "⚑ REFUSED — booby-trapped corpse" : "⟡ " + escapeHtml(state).toUpperCase()) +
        '</h4><p>' + escapeHtml(result.note || "no candidate was produced.") + '</p></div>' +
        (refused ? '<p class="sub-note" style="margin:10px 0 0">The exhume screen stopped the séance before any execution: ' +
          'the run\'s sandbox execution log is empty by design. Findings and the decision are on the hash-chained ledger.</p>' : "") +
        "</div>";
      return;
    }
    var survivor = result.survivor;
    var rows = snap.scorecards.map(function (c) {
      var pct = c.identical_pct == null ? "—" : Math.round(c.identical_pct * 1000) / 10;
      var kept = c.candidate === survivor;
      var verdict = kept && result.status === "safe-to-fork"
        ? '<span class="ok mono">✓ SAFE_TO_FORK</span>'
        : '<span class="no mono">✕ KILLED</span>';
      if (result.status === "inconclusive") {
        verdict = '<span class="mono" style="color:var(--gold)">INCONCLUSIVE</span>';
      }
      return '<div class="cand ' + (kept ? "kept" : "killed") + '">' +
        '<span class="br">' + c.candidate + "</span>" +
        '<span>' + pct + "% identical · " + c.examples + " inputs · api_diff " + (c.api_diff == null ? "—" : c.api_diff) +
        ' · <span class="mono" style="font-size:.68rem">' + escapeHtml(c.containment) + "</span></span>" +
        verdict + "</div>";
    }).join("");
    var statusLine = result.status
      ? '<p class="sub-note">run status: <span class="mono">' + result.status + "</span>" +
        (result.verdict ? " · gate verdict: <span class='mono'>" + result.verdict + "</span>" : "") +
        (result.pr ? ' · <a class="mono" style="color:var(--cyan)" href="' + (/^evidence-pr\//.test(result.pr) ? result.pr : "runs/" + snap.run_id + "/pr/PULL_REQUEST.md") + '">evidence PR</a>' : "") +
        "</p>"
      : '<p class="sub-note">séance in progress …</p>';
    $("autopsy-body").innerHTML =
      '<div class="split"><div class="card"><h3 class="sub">Behaviour-preservation proof <span class="tag">' +
      (snap.target || "") + "</span></h3>" + statusLine +
      '<div class="meter-wrap"><div class="meter-top"><span class="big' +
      (survivor && result.status === "safe-to-fork" ? "" : " bad") + ' tnum">' +
      Math.round((snap.scorecards.filter(function (c) { return c.candidate === survivor; })[0] || { identical_pct: 0 }).identical_pct * 1000) / 10 +
      '%</span><span class="lab">survivor · identical output</span></div><div class="meter' +
      (survivor && result.status === "safe-to-fork" ? "" : " danger") + '"><i style="width:' +
      Math.round((snap.scorecards.filter(function (c) { return c.candidate === survivor; })[0] || { identical_pct: 0 }).identical_pct * 100) +
      '%"></i></div></div></div>' +
      '<div class="card"><h3 class="sub">Candidates <span class="tag">the gate decides</span></h3>' +
      '<p class="sub-note">kept iff suite=PASS ∧ identical≥0.98 ∧ api_diff=0 — pure code.</p>' +
      '<div class="cands">' + rows + "</div></div></div>";
  }

  /* ---------- graveyard map: click a node to open its séance ---------- */
  [].slice.call(document.querySelectorAll(".mapnode")).forEach(function (node) {
    node.style.cursor = "pointer";
    node.addEventListener("click", function () {
      var name = node.getAttribute("data-name");
      var cat = (window.__catalog || []).filter(function (c) { return c.name === name; })[0];
      selTab(tabs[1]); tabs[1].focus();
      $("f-name").value = name;
      $("f-eco").value = cat ? cat.ecosystem : "npm";
      $("f-ex").focus();
      if (!cat) {
        feedLine("console", name + " is a catalog entry — real dead-ness metadata, no harness yet. Try docopt, mathbox, request or evil-leftpad.", "");
      }
    });
  });

  /* ---------- boot ---------- */
  function bootLive(catalog) {
    window.__catalog = catalog;
    renderStats(catalog, []);
    renderGraves(catalog);
    refreshRuns();
    listen();
    setInterval(refreshRuns, 4000);
  }
  function bootStatic() {
    staticMode = true;
    fetch("seed.json?t=" + Date.now()).then(function (r) { return r.json(); }).then(function (seed) {
      window.__catalog = seed.catalog;
      runs = seed.runs;
      renderStats(seed.catalog, seed.runs);
      renderGraves(seed.catalog);
      var current = seed.runs[seed.runs.length - 1];  // the runtime-jump revival
      currentRun = current.run_id;
      feedLine("console", "static snapshot — captured real runs below; open a live séance with: uv run seance serve", "");
      renderAutopsy(current);
      refreshRuns();
    }).catch(function (err) {
      feedLine("console", "no engine and no seed data: " + err.message, "error-line");
    });
  }
  function prefillFromURL() {
    var pkg = new URLSearchParams(location.search).get("pkg");
    if (!pkg) return;
    selTab(tabs[1]);
    $("f-name").value = pkg;
    $("f-eco").value = "";
    $("f-ex").focus();
  }
  fetch("api/catalog").then(function (r) {
    if (!r.ok) throw new Error("HTTP " + r.status);
    return r.json();
  }).then(function (catalog) {
    bootLive(catalog);
    prefillFromURL();
  }).catch(function () {
    bootStatic();
    prefillFromURL();
  });
})();
