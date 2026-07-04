# Rhetorical Patterns Observatory

A research pipeline that collects a **documented sample** of public online
discourse about antinatalism and childfree life, analyzes it for a fixed set of
five **rhetorical patterns**, and publishes **aggregate** findings as a static
site.

> **This measures rhetorical patterns, not honesty or intent.** The system
> classifies argumentative *technique*, not sincerity. It cannot detect lying,
> cannot read intent, and pattern presence is not proof of bad faith. All copy
> says "rhetorical pattern analysis," never "deception detection."

---

## ⚠️ Build status: rubric checkpoint

This repository is being built in the order the maintainer specified, with a
**mandatory stop at the rubric** for sign-off before anything is wired to it.

**Completed up to the checkpoint:**
- Repo scaffold, SQLite schema + migrations, storage layer (salted-hash author
  dedup, 180-day purge).
- Synthetic-only fixtures (`data/fixtures/`) — 30 labeled items covering all
  five patterns in **both** stance directions, reported-speech negatives, and
  non-English items.
- Collectors: Reddit (PRAW, official Data API, time-windowed sampling), News
  RSS (public feeds, headline+summary only), YouTube (built but **disabled by
  default**).
- Layer-1 deterministic features (`analysis/features.py`) — descriptive stats +
  a triage score; **does not** classify the five patterns.
- **`rubric/RUBRIC.md` + `rubric/rubric.json` (v0.2.0)** — the heart of the
  project, with verified literature citations for every pattern and for stance.
  v0.2.0 incorporates maintainer review: multi-label independence rule,
  `offtopic` short-circuit, uncalibrated-confidence note, a parentless-unit
  rule for the relational patterns, a `target` sub-field separating
  antinatalism from childfree choice, and tightened per-pattern criteria.

**➡️ Awaiting maintainer approval of [`rubric/RUBRIC.md`](rubric/RUBRIC.md) (v0.2.0).**

**Not yet built (resume after sign-off):** Layer-2 LLM annotation + validation
export, aggregation with statistical-reporting rules, the static site, the test
suite, the CI workflow, and the full README (setup, key acquisition, cost
estimates, retention/purge, validation κ ≥ 0.6 gate, sampling limitations,
YouTube + cron enablement).

---

## Ethics & legal posture (non-negotiable)

- **ToS compliance only.** Reddit via the official Data API (PRAW); news via
  public RSS; YouTube via the official Data API v3 (disabled by default). No
  HTML scraping, no unofficial workarounds. Reddit data is used for
  inference/annotation only, never model training, and raw content is never
  redistributed.
- **Synthetic fixtures only.** Everything committed under `data/fixtures/` is
  fully synthetic text authored for this repo. Real data lives only in the
  git-ignored local database.
- **No targeting infrastructure.** No usernames, IDs, profile links, flair, or
  avatars are ever stored or published. Author identifiers are salted-SHA-256
  hashed at ingestion for deduplication only; these hashes are **pseudonymized**
  (not anonymized) personal data and are purged with the raw text at 180 days.
- **Aggregate-only publication.** The site publishes frequencies, trends, and
  taxonomies. On-site examples are paraphrases or clearly-labeled synthetic
  composites — never verbatim quotes.
- **GDPR/DSGVO posture.** Legal basis: legitimate interest for public-interest
  research with Art. 89-style safeguards (minimization, pseudonymization,
  aggregate publication). Stores only text, timestamp, source, parent linkage,
  and hashed author. 180-day retention purge (`scripts/run_pipeline.py --purge`,
  implemented in `analysis/storage.purge_expired`). A contact + removal-request
  process will ship on the About page.

## Credentials

Copy `.env.example` to `.env` (git-ignored) and fill in keys. **No keys are
needed for the synthetic demo** — once the demo path is built, it will run from
a fresh clone with zero credentials. See `.env.example` for exactly which keys
go where.
