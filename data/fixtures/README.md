# Synthetic fixtures

**Every item in this directory is fully synthetic text written for this
repository.** No real scraped post, comment, headline, or username appears
here. Committing real collected content would redistribute user data publicly
and violate platform terms and data-minimization principles — so it is
forbidden. Real data lives only in the git-ignored local database
(`data/observatory.db`).

## Files

- `golden_items.json` — a hand-authored, labeled set used for:
  - **known-answer tests** of the Layer-1 feature extractor,
  - **offline demo annotation** (each item carries a `gold` block so the
    `--demo` pipeline can produce a `findings.json` with zero credentials),
  - **validation-harness tests** (agreement math runs against these labels).

## Item shape

```json
{
  "id": "fx_r_0001",
  "source": "reddit",              // reddit | rss
  "source_detail": "antinatalism", // subreddit or feed name (synthetic)
  "item_type": "submission",       // submission | comment | reply | headline
  "text": "…synthetic text…",
  "created_days_ago": 12,          // converted to a timestamp at load time
  "parent": "fx_r_0000",           // id of the item being replied to, or null
  "author": "syn_author_03",       // synthetic; hashed at load, never stored raw
  "lang": "en",                    // 'en' processed; others counted + skipped
  "gold": {
    "stance": "supportive",        // supportive | critical | mixed | offtopic
    "patterns": {
      "misrepresentation": 0,
      "fear_obligation": 0,
      "concern_troll": 0,
      "identity_dismissal": 0,
      "statistical_distortion": 0
    },
    "reported_speech": false,      // true = describes a pattern used by others
    "note": "why these labels (for reviewers and test rationale)"
  }
}
```

## Coverage the fixtures deliberately include

- **All five patterns**, each with clear positives.
- **Symmetry**: patterns attributed to *both* stance directions — including
  identity dismissal and misrepresentation used by childfree/antinatalist
  authors against pronatalist ones. The observatory audits all sides.
- **Reported-speech negatives**: e.g. "people always tell me I'll regret it"
  is NOT identity dismissal, because the author is quoting others, not
  pathologizing an interlocutor.
- **Clean items**: on-topic argument with no pattern, in both directions.
- **Parent linkage**: relational patterns (misrepresentation, concern-troll)
  always appear as replies whose `parent` is included, because they cannot be
  judged without the parent.
- **Non-English items**: counted in coverage stats and skipped by the
  English-only v1 language filter.
