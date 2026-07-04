"""Static-site build: inject findings.json + rubric.json into templates.

Reads:
  site/data/findings.json   (produced by analysis.aggregate)
  rubric/rubric.json
  site/assets/{styles.css, app.js, vendor/chart.min.js?}

Writes a self-contained folder to site/dist/ that works as a plain directory on
GitHub Pages or Netlify (open index.html). Data is injected INLINE as
window.FINDINGS / window.RUBRIC so pages render from file:// too; findings.json
and findings.csv are also copied for download.

Chart.js: uses a vendored local copy (site/assets/vendor/chart.min.js) when
present (so the site is fully offline / screenshot-verifiable), otherwise falls
back to the jsDelivr CDN.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_REPO = _HERE.parent
DATA_DIR = _HERE / "data"
ASSETS = _HERE / "assets"
DIST = _HERE / "dist"
RUBRIC_PATH = _REPO / "rubric" / "rubric.json"
CDN_CHART = "https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"

NAV = [
    ("index.html", "Home"),
    ("methodology.html", "Methodology & Limitations"),
    ("rubric.html", "Rubric"),
    ("about.html", "About & Contact"),
]


def _inline_json(name: str, obj) -> str:
    s = json.dumps(obj, ensure_ascii=False)
    s = s.replace("</", "<\\/")  # avoid breaking out of the <script> tag
    return f"window.{name} = {s};"


def _page(title: str, body: str, chart_src: str, active: str) -> str:
    nav = " ".join(
        f'<a href="{href}"{" aria-current=page" if href == active else ""}>{label}</a>'
        for href, label in NAV
    )
    chart_tag = f'<script src="{chart_src}"></script>' if chart_src else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — Rhetorical Patterns Observatory</title>
<link rel="stylesheet" href="assets/styles.css">
</head>
<body>
<header class="site"><div class="wrap">
  <span class="brand">Rhetorical Patterns Observatory</span>
  <nav>{nav}</nav>
</div></header>
<main>
{body}
</main>
<footer class="site"><div class="wrap">
  <p><b>Measures rhetorical patterns, not honesty or intent.</b> This project
  classifies argumentative technique, not sincerity. It cannot detect lying,
  cannot read intent, and pattern presence is not proof of bad faith.</p>
  <p class="small" id="meta-line"></p>
  <p class="small">Aggregate-only. Illustrative text is synthetic or paraphrased,
  never a verbatim quote. See <a href="about.html">removal requests</a>.</p>
</div></footer>
{chart_tag}
<script id="data-findings">{{FINDINGS}}</script>
<script id="data-rubric">{{RUBRIC}}</script>
<script src="assets/app.js"></script>
</body>
</html>
"""


def _headline_html(findings: dict) -> str:
    rows = [r for r in findings["pattern_frequency_overall"] if not r["suppressed"]]
    rows.sort(key=lambda r: -(r["proportion"] or 0))
    if not rows:
        return '<p class="suppressed">No pattern cleared the minimum sample size for publication.</p>'
    items = []
    for r in rows[:3]:
        items.append(
            f"<li><b>{r['label']}</b> appeared in "
            f"{r['proportion']*100:.1f}% of sampled units "
            f"(95% CI {r['ci_low']*100:.1f}–{r['ci_high']*100:.1f}%, n={r['n']}).</li>"
        )
    return "<ul>" + "".join(items) + "</ul>"


def _home_body(findings: dict) -> str:
    demo = findings["meta"].get("is_demo")
    demo_banner = (
        '<p class="honesty"><b>Demo data.</b> These figures come from synthetic '
        'fixtures, not real collected discourse. They exist to demonstrate the '
        'pipeline and the statistical guardrails end-to-end.</p>' if demo else ""
    )
    return f"""
<h1>What rhetorical patterns show up in this discourse?</h1>
<p class="lead">A research view of five rhetorical patterns in public discussion
of antinatalism and childfree life — reported in aggregate, from a documented
sample, with confidence intervals and a hard minimum sample size.</p>
<p class="honesty"><b>Measures rhetorical patterns, not honesty or intent.</b>
The system classifies argumentative technique. It cannot detect lying or read
intent, and a pattern being present is not proof of bad faith.</p>
{demo_banner}

<div class="card">
  <h2>Headline findings</h2>
  {_headline_html(findings)}
  <p class="small">Each figure is a proportion of sampled units with a 95% Wilson
  interval. No proportion is published from a group smaller than
  {findings['meta']['min_cell']} units.</p>
</div>

<div class="card">
  <h2>Pattern frequency by stance</h2>
  <div class="chart-box"><canvas id="chart-by-stance"></canvas></div>
  <p class="caption"><b>What this shows:</b> how often each pattern was annotated
  within each stance group, as a percentage with 95% intervals.
  <b>What this does not show:</b> honesty, intent, or which side is "right" —
  only how often a technique appears in this sample. Groups under
  {findings['meta']['min_cell']} units are omitted.</p>
</div>

<div class="card">
  <h2>Sampled trend over the window</h2>
  <div class="chart-box"><canvas id="chart-trend"></canvas></div>
  <p class="caption"><b>What this shows:</b> weekly counts of each pattern across
  the sampled window. <b>What this does not show:</b> any rising or falling
  trend — no directional claim is made without a stated statistical test, which
  v1 does not run.</p>
</div>

<div class="card">
  <h2>Pattern co-occurrence</h2>
  <div class="chart-box"><canvas id="chart-cooccurrence"></canvas></div>
  <p class="caption"><b>What this shows:</b> how many units carried two patterns
  at once. <b>What this does not show:</b> that one pattern causes another —
  co-occurrence is association only.</p>
</div>

<div class="card downloads">
  <h2>Download the aggregate data</h2>
  <p><a href="data/findings.csv">findings.csv</a> · <a href="data/findings.json">findings.json</a></p>
  <p class="small">Aggregate figures only. No raw posts, comments, usernames, or
  account identifiers are included or published.</p>
</div>
"""


def _methodology_body(findings: dict, rubric: dict) -> str:
    limit = rubric["stance"]["target"]["methodology_limitation_text"]
    return f"""
<h1>Methodology &amp; limitations</h1>
<p class="lead">How the numbers are produced, what they can and cannot support,
and the safeguards around the data.</p>

<h2>What this is — and is not</h2>
<p class="honesty">This classifies <b>rhetorical technique</b>, not sincerity.
It <b>cannot</b> detect lying, <b>cannot</b> read intent, and a pattern's
presence is <b>not</b> proof of bad faith. All figures describe a sample of
text, not the people who wrote it.</p>

<h2>Sampling frame and its gaps</h2>
<ul class="criteria">
  <li><b>Reddit (primary):</b> r/antinatalism and r/childfree via the official
  Data API, submissions + top-level comments + first-level replies. Reddit
  listing endpoints cap at roughly 1,000 items per listing, so full coverage of
  an active period is <b>not</b> retrievable. Collection uses time-windowed API
  search and logs exactly what each window returned. Every figure is drawn from
  a <b>documented sample, never a census.</b></li>
  <li><b>News RSS (secondary):</b> public feeds; headlines + summaries only.</li>
  <li><b>Language:</b> English-only in v1 (the feature lexicons are English).
  Non-English items are detected, counted in coverage, and skipped.</li>
  <li><b>YouTube:</b> module built but disabled by default.</li>
</ul>
<table>
  <thead><tr><th>Source</th><th>Detail</th><th>Window</th><th class="num">Requested</th><th class="num">Retrieved</th><th class="num">Skipped (lang)</th></tr></thead>
  <tbody id="coverage-body"></tbody>
</table>

<h2>Two-layer classification</h2>
<p><b>Layer 1</b> computes deterministic linguistic features (hedging, pronoun
distribution, second-person density, emotion loading, question/imperative
ratios) for descriptive statistics and to triage which items receive Layer 2.
Layer 1 does <b>not</b> classify the five patterns. <b>Layer 2</b> is an LLM
annotation at temperature 0, constrained to the rubric’s JSON schema, with the
rubric embedded verbatim; every annotation records the model ID and rubric
version, and results are cached by content + rubric version + model.</p>

<h2>Validation and the κ ≥ 0.6 gate</h2>
<p>Before any pattern is published, a stratified ~200-item validation set is
hand-labeled and human–model agreement (Cohen’s κ) is computed per pattern.
<b>Nothing is published for a pattern below κ = 0.6</b>; the rubric wording is
revised and re-validated instead. κ values and validation-derived error rates
are reported here and carried as caveats beside headline frequencies.</p>
<table>
  <thead><tr><th>Pattern</th><th class="num">Cohen’s κ</th><th class="num">n</th><th>Publication gate</th></tr></thead>
  <tbody id="validation-body"></tbody>
</table>

<h2>Statistical reporting rules</h2>
<ul class="criteria">
  <li>Wilson score confidence intervals on every published proportion.</li>
  <li>No proportion published from any group with n &lt; {findings['meta']['min_cell']}.</li>
  <li>Trends are descriptive only; no rising/falling claim without a stated test.</li>
  <li>Co-occurrence is association, not causation.</li>
  <li>Confidence scores are uncalibrated triage signals and are never published.</li>
  <li>Coordination / clustering analysis is cut from v1 (false-positive rate too
  high to publish responsibly).</li>
</ul>

<h2>Stance, target, and a known limitation</h2>
<p>{limit}</p>

<h2>Data protection: pseudonymization &amp; retention</h2>
<ul class="criteria">
  <li>Stored fields: text, timestamp, source, parent linkage, a salted-SHA-256
  <b>hash</b> of the author (for deduplication only), and language.</li>
  <li>No usernames, account IDs, profile links, flair, or avatars are ever
  stored or published.</li>
  <li>Hashed author IDs are <b>pseudonymized</b> personal data (not anonymized)
  and are covered by the same retention policy as raw text.</li>
  <li><b>Retention:</b> raw items and hashes are deleted after 180 days;
  aggregates are kept. Legal basis: legitimate interest for public-interest
  research with Article 89-style safeguards (minimization, pseudonymization,
  aggregate-only publication).</li>
</ul>

<h2>Positionality statement</h2>
<p class="placeholder">[PLACEHOLDER — to be written by the maintainer.] The
maintainer is a participant in the childfree/antinatalist community analyzing
discourse that includes their own side. The symmetric rubric (the same standard
applied to all directions) and the published validation figures are the
safeguards against one-sided analysis.</p>
"""


def _rubric_body() -> str:
    return """
<h1>The rubric</h1>
<p class="lead">Rendered from the machine-readable <code>rubric.json</code>. The
rubric classifies rhetorical technique by structure, with verified anchoring
literature, inclusion/exclusion criteria, and synthetic examples.</p>
<div id="rubric-host"></div>
"""


def _about_body() -> str:
    return """
<h1>About &amp; contact</h1>
<p class="lead">A calm, educational look at rhetorical technique in a contested
discourse — auditing all sides, including the maintainer’s own community.</p>

<h2>Principles</h2>
<ul class="criteria">
  <li>Critique ideas and rhetorical structures, never individuals or groups.</li>
  <li>Report technique frequency, not sincerity, intent, or honesty.</li>
  <li>Publish aggregates only; illustrate with synthetic or paraphrased text,
  never verbatim quotes.</li>
  <li>Apply the same rubric symmetrically to pro- and anti-natalist content.</li>
</ul>

<h2>Contact &amp; removal requests</h2>
<p class="placeholder">[PLACEHOLDER — maintainer to add a real contact address.]
Contact: <span class="mono">contact@example.org</span></p>
<p>The site publishes only aggregates and never stores or shows account
identifiers, so individual posts are not exposed. If you nonetheless want to
raise a concern or request that data associated with you be excluded:</p>
<ul class="criteria">
  <li>Email the address above with enough detail to locate the relevant source
  (e.g. subreddit and approximate date range). Do not send personal data you
  don’t need to.</li>
  <li><b>Response process:</b> we acknowledge within 30 days, and where an item
  can be identified in the local database we delete it and its derived features
  and annotations. Because raw data is purged at 180 days and only aggregates
  persist, most content ages out automatically.</li>
</ul>
"""


def build() -> dict:
    findings = json.loads((DATA_DIR / "findings.json").read_text(encoding="utf-8"))
    rubric = json.loads(RUBRIC_PATH.read_text(encoding="utf-8"))

    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST / "assets").mkdir(parents=True)
    (DIST / "data").mkdir(parents=True)

    # assets
    shutil.copy2(ASSETS / "styles.css", DIST / "assets" / "styles.css")
    shutil.copy2(ASSETS / "app.js", DIST / "assets" / "app.js")
    vendor = ASSETS / "vendor" / "chart.min.js"
    if vendor.exists():
        (DIST / "assets" / "vendor").mkdir(parents=True, exist_ok=True)
        shutil.copy2(vendor, DIST / "assets" / "vendor" / "chart.min.js")
        chart_src = "assets/vendor/chart.min.js"
    else:
        chart_src = CDN_CHART

    # data downloads
    shutil.copy2(DATA_DIR / "findings.json", DIST / "data" / "findings.json")
    csv_path = DATA_DIR / "findings.csv"
    if csv_path.exists():
        shutil.copy2(csv_path, DIST / "data" / "findings.csv")

    data_scripts = {
        "{FINDINGS}": _inline_json("FINDINGS", findings),
        "{RUBRIC}": _inline_json("RUBRIC", rubric),
    }

    pages = {
        "index.html": _page("Home", _home_body(findings), chart_src, "index.html"),
        "methodology.html": _page("Methodology & Limitations", _methodology_body(findings, rubric), chart_src, "methodology.html"),
        "rubric.html": _page("Rubric", _rubric_body(), chart_src, "rubric.html"),
        "about.html": _page("About & Contact", _about_body(), chart_src, "about.html"),
    }
    for name, html in pages.items():
        for token, script in data_scripts.items():
            html = html.replace(token, script)
        (DIST / name).write_text(html, encoding="utf-8")

    return {"dist": str(DIST), "pages": list(pages), "chart_src": chart_src}


if __name__ == "__main__":
    print(build())
