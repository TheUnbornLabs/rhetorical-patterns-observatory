# Rhetorical Patterns Observatory

A research pipeline that collects a **documented sample** of public online
discourse about antinatalism and childfree life, analyzes it for five defined
**rhetorical patterns**, and publishes **aggregate** findings as a static site
(GitHub Pages or Netlify).

> **This measures rhetorical patterns, not honesty or intent.** The system
> classifies argumentative *technique*, not sincerity. It **cannot** detect
> lying, **cannot** read intent, and a pattern being present is **not** proof of
> bad faith. All copy says "rhetorical pattern analysis," never "deception
> detection."

---

## Quickstart — the demo needs zero credentials

```bash
python -m pip install pytest          # only dependency for the demo + tests
python scripts/run_pipeline.py --demo # fixtures → features → annotate → aggregate → build
python -m http.server -d site/dist    # open http://localhost:8000
```

`--demo` runs the whole pipeline on **synthetic fixtures** (no API keys), writes
`site/data/findings.json` + `findings.csv`, and builds the four-page site into
`site/dist/`. Run the tests with `python -m pytest -q` (48 tests, synthetic data
only — no live API).

---

## What it does, in five patterns

Classification targets exactly these patterns (see [`rubric/RUBRIC.md`](rubric/RUBRIC.md)),
each with verified anchoring literature, inclusion/exclusion criteria, and
synthetic examples:

1. **Misrepresentation before rebuttal** (straw man)
2. **Fear-and-obligation appeals** (threatened outcomes / duty)
3. **Disingenuous-sympathy framing** (concern-troll structure, by form only)
4. **Identity dismissal** (pathologizing the arguer — applies in all directions)
5. **Statistical distortion** (catastrophizing, base-rate omission, cherry-picking)

Plus a per-item **stance** (`supportive` / `critical` / `mixed` / `offtopic`) and
a **target** (`antinatalism` / `childfree_choice` / `both` / `na`) so symmetric
reporting is operationalized, not assumed.

---

## Architecture

```
collector/     praw_collector · rss_collector · youtube_collector (disabled)
analysis/      features.py (Layer 1) · annotate.py (Layer 2) · aggregate.py
               validation.py · fixtures.py · demo_data.py · storage.py
  experimental/  clustering.py  (UNPUBLISHED — walled off from findings.json)
rubric/        RUBRIC.md + rubric.json   (versioned, kept in lock-step)
data/          observatory.db (git-ignored) · fixtures/ (synthetic, committed) · lexicons/
site/          assets/ · build_site.py · data/findings.{json,csv} (the only bridge)
tests/         pytest against synthetic fixtures
scripts/       run_pipeline.py  (--collect --analyze --aggregate --build --demo --purge)
.github/       workflows/pipeline.yml  (workflow_dispatch only)
```

**Two-layer classification.** *Layer 1* (`features.py`) computes deterministic
linguistic features (hedging, pronoun distribution, second-person density,
emotion loading, question/imperative ratios) for descriptive stats and to
**triage** which items get Layer 2. Layer 1 does **not** classify the five
patterns. *Layer 2* (`annotate.py`) is a temperature-0 LLM annotation with the
rubric embedded verbatim and JSON-schema-constrained output; every annotation
records the model ID and rubric version, and the cache key is
`content-hash + rubric-version + model-id`, so reruns are free and reproducible.

---

## Setup for real data

Copy the template and fill it in (the file is git-ignored):

```bash
cp .env.example .env
```

### Key acquisition

| Key | Where to get it | Needed for |
|---|---|---|
| `AUTHOR_HASH_SALT` | Generate: `python -c "import secrets; print(secrets.token_hex(32))"` | Any real collection (salted author hashing) |
| `REDDIT_CLIENT_ID` / `REDDIT_CLIENT_SECRET` / `REDDIT_USER_AGENT` | Create a "script" app at <https://www.reddit.com/prefs/apps> | Reddit collection |
| `ANTHROPIC_API_KEY` / `ANTHROPIC_MODEL` | <https://console.anthropic.com/> | Layer-2 annotation |
| `YOUTUBE_API_KEY` / `YOUTUBE_ENABLED` | Google Cloud console (YouTube Data API v3) | YouTube (off by default) |

If keys are absent, everything still builds and verifies against synthetic
fixtures via `--demo`.

### Running the real pipeline

```bash
python scripts/run_pipeline.py --collect                 # Reddit + News RSS
python scripts/run_pipeline.py --analyze --sample 200    # Layer 1 + Layer 2 (partial)
python scripts/run_pipeline.py --aggregate --build       # findings + site
python scripts/run_pipeline.py --purge                   # 180-day retention purge
```

### Per-run cost estimate

Layer-2 annotation prints an estimate before running and **requires confirmation
for any run over 1,000 items**. Indicative marginal cost (≈350 input + 180
output tokens per item):

| Items | claude-haiku-4-5 | claude-sonnet-5 | claude-opus-4-8 |
|---:|---:|---:|---:|
| 1,000 | ~$1.25 | ~$3.75 | ~$6.25 |
| 5,000 | ~$6.25 | ~$18.75 | ~$31.25 |
| 20,000 | ~$25.00 | ~$75.00 | ~$125.00 |

(Estimates only; caching makes reruns free. Update the price table in
`analysis/annotate.py` when pricing changes.) Use `--sample N` for cheap partial
passes.

---

## Validation protocol and the κ ≥ 0.6 gate

**No pattern is published until it passes validation.**

```bash
# 1. Export a stratified ~200-item labeling sheet (by source, stance, triage):
python -c "from analysis import storage, validation; \
c=storage.init_db('data/observatory.db'); \
print(validation.export_validation_set(c,'data/validation/set.csv',\
rubric_version='0.2.0', model_id='claude-sonnet-5', n=200))"
# 2. Hand-label the human_* columns in that CSV with the rubric beside you.
# 3. Score human–model agreement (Cohen's κ) per pattern:
python -c "from analysis import storage, validation; \
c=storage.init_db('data/observatory.db'); \
print(validation.compute_agreement(c,'data/validation/set.csv',\
rubric_version='0.2.0', model_id='claude-sonnet-5'))"
```

**Publish nothing for any pattern below κ = 0.6** — revise the rubric wording and
re-validate instead. κ values and validation-derived error rates are shown on
the methodology page and carried as caveats beside headline frequencies. The
validation CSV is git-ignored (it may contain sampled real text).

---

## Statistical reporting rules (applied to every published number)

- **Wilson** confidence intervals on all proportions.
- **No proportion published from any group with n < 50** (suppressed, not shown).
- Trends are **descriptive only**; no rising/falling claim without a stated test.
- Co-occurrence carries a **correlation-not-causation** note.
- Confidence scores are **uncalibrated** triage signals and are never published.
- **Coordination/clustering** is cut from v1 (`analysis/experimental/`, unpublished).

---

## Ethics, privacy, and retention (non-negotiable)

- **ToS compliance only.** Reddit via the official Data API (PRAW), authenticated,
  rate-limits respected; news via public RSS (headline + summary only); YouTube
  via the official Data API v3 (disabled by default). No HTML scraping, no
  unofficial workarounds. Reddit data is used for inference/annotation only,
  never model training, and raw content is never redistributed.
- **Synthetic fixtures only.** Everything under `data/fixtures/` is fully
  synthetic text authored for this repo. Real data lives only in the git-ignored
  local database.
- **No targeting infrastructure.** No usernames, IDs, profile links, flair, or
  avatars are ever stored or published. Author identifiers are salted-SHA-256
  **hashed at ingestion for deduplication only**. These hashes are
  **pseudonymized** (not anonymized) personal data and share the retention
  policy of raw text.
- **Aggregate-only publication.** The site publishes frequencies, trends, and
  taxonomies; on-site examples are synthetic or paraphrased, never verbatim.
- **Sampling honesty.** Reddit listing endpoints cap at ~1,000 items per listing,
  so full coverage of an active period is not retrievable. Collection uses
  time-windowed API search and logs exactly what each window returned; every
  published figure is framed as a **documented sample, never a census**.
- **GDPR/DSGVO posture.** Legal basis: legitimate interest for public-interest
  research with Article 89-style safeguards. Stored: text, timestamp, source,
  parent linkage, hashed author, language. **Retention: raw items and hashes are
  deleted after 180 days** (`--purge`, in `storage.purge_expired`); aggregates
  are kept. The About page carries a contact address and a removal-request
  process (acknowledge within 30 days; delete identifiable items).

The **NRC Emotion Lexicon** is not redistributed here (license); place it locally
per [`data/lexicons/README.md`](data/lexicons/README.md). A labeled demo affect
list is the license-clean fallback.

---

## Enabling the optional pieces

### YouTube collector
The module is inert unless **both** hold: `YOUTUBE_ENABLED=true` and
`YOUTUBE_API_KEY` set in `.env`. Then `run_pipeline.py --collect` will include
it (or call `collector.youtube_collector.collect` directly). Comments are
treated exactly like Reddit comments: English only, authors hashed for dedup,
purged at 180 days, never redistributed.

### Scheduled runs (cron)
`.github/workflows/pipeline.yml` ships **`workflow_dispatch` only**. Review cost
and output quality first, then uncomment the `schedule:` block to enable a cron.
Live runs read collection/annotation secrets from repository secrets
(`AUTHOR_HASH_SALT`, `REDDIT_*`, `ANTHROPIC_*`) and deploy the built site to
GitHub Pages; the live job also force-commits the published `findings.*` (they
are git-ignored locally to keep demo runs from churning the repo).

---

## Positionality

The maintainer is a participant in the childfree/antinatalist community
analyzing discourse that includes their own side. The **symmetric rubric** (the
same standard applied to all directions) and the **published validation figures**
are the safeguards. A full positionality statement is a marked placeholder on
the methodology page for the maintainer to complete.

---

## License / data note

Code may be used per the repository license. **Collected data is never
redistributed**; only synthetic fixtures and aggregate findings are shareable.
