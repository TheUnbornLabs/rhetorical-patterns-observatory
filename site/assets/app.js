/* Rhetorical Patterns Observatory — client rendering.
 * Data is injected inline as window.FINDINGS and window.RUBRIC by the Python
 * build (so pages work from file:// and GitHub Pages without fetch/CORS).
 * Charts use Chart.js; a custom plugin draws a footer INSIDE the chart area
 * (title, date range, n, and the honesty line) so a screenshot always carries
 * the caveat with the pixels.
 */
(function () {
  "use strict";
  var F = window.FINDINGS || null;
  var R = window.RUBRIC || null;

  var STANCE_COLORS = {
    supportive: "#4c72a8", critical: "#b0894f",
    mixed: "#7d8b99", offtopic: "#b7bdc2"
  };
  var PATTERN_SEQ = ["#3f5d78", "#6b8caf", "#9aa9b4", "#b0894f", "#8c7250"];

  function fmtDate(ts) {
    if (!ts && ts !== 0) return "n/a";
    var d = new Date(ts * 1000);
    return d.toISOString().slice(0, 10);
  }
  function dateRangeText() {
    if (!F || !F.meta || !F.meta.date_range) return "";
    return fmtDate(F.meta.date_range.start) + " to " + fmtDate(F.meta.date_range.end);
  }

  var FOOTER_PAD = 46; // reserve bottom space; set in each chart's options.layout

  /* ---- Footer-inside-canvas plugin (draw only; never mutate chart.options) ---- */
  function footerPlugin(titleText, nText) {
    return {
      id: "embeddedFooter",
      afterDraw: function (chart) {
        var ctx = chart.ctx, area = chart.chartArea, w = chart.width, h = chart.height;
        var y = h - 40;
        ctx.save();
        ctx.fillStyle = "#f0eee9";
        ctx.fillRect(0, y, w, 40);
        ctx.strokeStyle = "#e2ded7"; ctx.beginPath();
        ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
        ctx.fillStyle = "#55606a";
        ctx.font = "600 11px -apple-system, Segoe UI, Roboto, sans-serif";
        var line1 = titleText + "  ·  " + dateRangeText() + "  ·  " + nText;
        ctx.fillText(line1, 10, y + 16);
        ctx.fillStyle = "#8a6d2e";
        ctx.font = "italic 11px -apple-system, Segoe UI, Roboto, sans-serif";
        ctx.fillText("Measures rhetorical patterns, not honesty or intent.", 10, y + 32);
        ctx.restore();
      }
    };
  }

  function patternLabel(key) {
    if (R && R.patterns && R.patterns[key]) return R.patterns[key].label;
    return key;
  }

  /* ---- Chart 1: pattern frequency by stance (grouped bar) ---- */
  function renderByStance(canvasId) {
    var el = document.getElementById(canvasId);
    if (!el || !F) return;
    var patterns = F.pattern_frequency_overall.map(function (r) { return r.pattern; });
    var stances = ["supportive", "critical", "mixed"]; // offtopic omitted (short-circuited)
    var datasets = stances.map(function (st) {
      var byKey = {};
      F.pattern_by_stance.forEach(function (c) { if (c.stance === st) byKey[c.pattern] = c; });
      return {
        label: st,
        backgroundColor: STANCE_COLORS[st],
        data: patterns.map(function (p) {
          var c = byKey[p];
          return (c && !c.suppressed && c.proportion != null) ? +(c.proportion * 100).toFixed(1) : null;
        }),
        _cells: patterns.map(function (p) { return byKey[p]; })
      };
    });
    new Chart(el, {
      type: "bar",
      data: { labels: patterns.map(patternLabel), datasets: datasets },
      options: {
        responsive: true, maintainAspectRatio: false, animation: false,
        layout: { padding: { bottom: FOOTER_PAD } },
        scales: { y: { beginAtZero: true, title: { display: true, text: "% of units in stance" } } },
        plugins: {
          legend: { position: "top" },
          tooltip: { callbacks: { label: function (ctx) {
            var c = ctx.dataset._cells[ctx.dataIndex];
            if (!c || c.suppressed) return ctx.dataset.label + ": suppressed (n<" + F.meta.min_cell + ")";
            return ctx.dataset.label + ": " + (c.proportion * 100).toFixed(1) + "% " +
                   "(95% CI " + (c.ci_low * 100).toFixed(1) + "–" + (c.ci_high * 100).toFixed(1) + "%, n=" + c.n + ", k=" + c.k + ")";
          } } }
        }
      },
      plugins: [footerPlugin("Pattern frequency by stance", "n=" + F.meta.n_annotated)]
    });
  }

  /* ---- Chart 2: descriptive weekly trend (line) ---- */
  function renderTrend(canvasId) {
    var el = document.getElementById(canvasId);
    if (!el || !F) return;
    var buckets = F.trend.buckets;
    var patterns = F.pattern_frequency_overall.map(function (r) { return r.pattern; });
    var datasets = patterns.map(function (p, i) {
      return {
        label: patternLabel(p), borderColor: PATTERN_SEQ[i % PATTERN_SEQ.length],
        backgroundColor: PATTERN_SEQ[i % PATTERN_SEQ.length], tension: 0.25,
        data: buckets.map(function (b) { return b[p]; }), fill: false, pointRadius: 2
      };
    });
    new Chart(el, {
      type: "line",
      data: { labels: buckets.map(function (b) { return fmtDate(b.week_start); }), datasets: datasets },
      options: {
        responsive: true, maintainAspectRatio: false, animation: false,
        layout: { padding: { bottom: FOOTER_PAD } },
        scales: { y: { beginAtZero: true, title: { display: true, text: "count of units (per week)" } } },
        plugins: { legend: { position: "top" } }
      },
      plugins: [footerPlugin("Weekly pattern counts (descriptive)", "n=" + F.meta.n_annotated)]
    });
  }

  /* ---- Chart 3: co-occurrence (horizontal bar of pairs) ---- */
  function renderCooccurrence(canvasId) {
    var el = document.getElementById(canvasId);
    if (!el || !F) return;
    var keys = F.cooccurrence.patterns, m = F.cooccurrence.matrix, pairs = [];
    for (var i = 0; i < keys.length; i++) {
      for (var j = i + 1; j < keys.length; j++) {
        if (m[i][j] > 0) pairs.push({ label: patternLabel(keys[i]) + " + " + patternLabel(keys[j]), v: m[i][j] });
      }
    }
    pairs.sort(function (a, b) { return b.v - a.v; });
    new Chart(el, {
      type: "bar",
      data: { labels: pairs.map(function (p) { return p.label; }),
        datasets: [{ label: "co-occurring units", data: pairs.map(function (p) { return p.v; }),
          backgroundColor: "#6b8caf" }] },
      options: {
        indexAxis: "y", responsive: true, maintainAspectRatio: false, animation: false,
        layout: { padding: { bottom: FOOTER_PAD } },
        scales: { x: { beginAtZero: true, title: { display: true, text: "count of units where both appear" } } },
        plugins: { legend: { display: false } }
      },
      plugins: [footerPlugin("Pattern co-occurrence (association, not causation)", "n=" + F.meta.n_annotated)]
    });
  }

  /* ---- Methodology: validation table + coverage ---- */
  function renderMethodology() {
    if (!F) return;
    var vEl = document.getElementById("validation-body");
    if (vEl) {
      var v = F.validation;
      if (!v || v.status !== "computed") {
        vEl.innerHTML = '<tr><td colspan="4" class="suppressed">Validation not yet run. ' +
          'Per-pattern Cohen’s κ and the κ≥0.6 publication gate populate here once ' +
          'the human-labeled validation set is scored.</td></tr>';
      } else {
        var keys = Object.keys(v.patterns);
        vEl.innerHTML = keys.map(function (k) {
          var p = v.patterns[k];
          var badge = p.publishable ? '<span class="pass">publishable</span>' : '<span class="block">blocked (κ&lt;0.6)</span>';
          return "<tr><td>" + patternLabel(k) + "</td><td class='num'>" +
            (p.kappa == null ? "n/a" : p.kappa) + "</td><td class='num'>" + p.n + "</td><td>" + badge + "</td></tr>";
        }).join("");
      }
    }
    var cEl = document.getElementById("coverage-body");
    if (cEl && F.coverage) {
      cEl.innerHTML = F.coverage.windows.map(function (w) {
        return "<tr><td>" + w.source + "</td><td>" + w.source_detail + "</td><td>" + w.window_label +
          "</td><td class='num'>" + (w.requested == null ? "" : w.requested) + "</td><td class='num'>" +
          (w.retrieved == null ? "" : w.retrieved) + "</td><td class='num'>" + (w.skipped_lang || 0) + "</td></tr>";
      }).join("") || '<tr><td colspan="6" class="suppressed">No live collection windows logged (demo uses synthetic fixtures).</td></tr>';
    }
    var mEl = document.getElementById("meta-line");
    if (mEl) mEl.textContent = "rubric v" + F.meta.rubric_version + " · model " + F.meta.model_id +
      " · " + F.meta.n_annotated + " annotated units · " + dateRangeText() +
      (F.meta.is_demo ? " · DEMO (synthetic fixtures)" : "");
  }

  /* ---- Rubric page: render from rubric.json ---- */
  function renderRubric() {
    var host = document.getElementById("rubric-host");
    if (!host || !R) return;
    var html = "";
    html += '<p class="honesty">' + esc(R.honesty_statement) + "</p>";
    html += "<h2>Stance and target</h2>";
    html += "<p>" + esc(R.stance.note) + "</p><ul class='criteria'>";
    Object.keys(R.stance.values).forEach(function (k) {
      html += "<li><b>" + esc(k) + "</b> — " + esc(R.stance.values[k]) + "</li>";
    });
    html += "</ul>";
    html += "<p class='small'>" + esc(R.stance.target.rationale) + "</p>";
    R.stance.citations.forEach(function (c) { html += '<p class="cite">' + esc(c) + "</p>"; });

    Object.keys(R.patterns).forEach(function (key) {
      var p = R.patterns[key];
      html += "<h2>" + esc(p.label) + "</h2>";
      html += "<p>" + esc(p.definition) + "</p>";
      if (p.verification_note) html += '<p class="honesty">' + esc(p.verification_note) + "</p>";
      html += "<h3>Inclusion</h3><ul class='criteria'>";
      p.inclusion.forEach(function (c) { html += "<li>" + esc(c) + "</li>"; });
      html += "</ul><h3>Exclusion</h3><ul class='criteria'>";
      p.exclusion.forEach(function (c) { html += "<li>" + esc(c) + "</li>"; });
      html += "</ul><h3>Anchoring literature</h3>";
      p.citations.forEach(function (c) { html += '<p class="cite">' + esc(c) + "</p>"; });
      html += "<h3>Synthetic examples</h3>";
      p.examples.forEach(function (ex) {
        var labels = ex.labels && ex.labels.length ? ex.labels.join(", ") : "none (negative)";
        html += '<div class="example">“' + esc(ex.text) + '”<div class="labels">labels: ' +
          esc(labels) + " · stance: " + esc(ex.stance) + " · target: " + esc(ex.target) + "</div></div>";
      });
    });
    host.innerHTML = html;
  }

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }

  /* ---- boot per-page ---- */
  function guard(name, fn) {
    try { fn(); } catch (e) { console.error("[render:" + name + "]", e && e.stack ? e.stack : e); }
  }
  document.addEventListener("DOMContentLoaded", function () {
    if (document.getElementById("chart-by-stance")) guard("by-stance", function () { renderByStance("chart-by-stance"); });
    if (document.getElementById("chart-trend")) guard("trend", function () { renderTrend("chart-trend"); });
    if (document.getElementById("chart-cooccurrence")) guard("cooccurrence", function () { renderCooccurrence("chart-cooccurrence"); });
    guard("methodology", renderMethodology);
    guard("rubric", renderRubric);
  });
})();
