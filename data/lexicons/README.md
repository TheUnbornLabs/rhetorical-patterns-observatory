# Lexicons

## NRC Emotion Lexicon (EmoLex) — NOT bundled here

Layer-1 emotion features are designed to use the **NRC Word-Emotion
Association Lexicon (EmoLex)** by Saif M. Mohammad and Peter D. Turney.

**We do not commit the NRC lexicon to this repository**, because its terms
permit free use for research but restrict redistribution. To use it:

1. Download it from the official page:
   <https://saifmohammad.com/WebPages/NRC-Emotion-Lexicon.htm>
2. Place the file here as:
   `data/lexicons/NRC-Emotion-Lexicon-Wordlevel-v0.92.txt`
   (this path is git-ignored).
3. `analysis/features.py` auto-detects and loads it when present.

**Required citation (research use):**

> Saif M. Mohammad and Peter D. Turney. (2013). *Crowdsourcing a Word–Emotion
> Association Lexicon.* Computational Intelligence, 29(3), 436–465.

Also commonly cited:

> Saif M. Mohammad and Peter D. Turney. (2010). *Emotions Evoked by Common
> Words and Phrases: Using Mechanical Turk to Create an Emotion Lexicon.* In
> Proceedings of the NAACL-HLT Workshop on Computational Approaches to Analysis
> and Generation of Emotion in Text.

**License note:** free for research; do not redistribute the lexicon file.
See the NRC page for the full terms. Because of this, the file stays local and
git-ignored — the same posture we take toward raw collected data.

## Demo fallback (bundled, license-clean)

When the NRC file is absent (e.g. the `--demo` path from a fresh clone),
`features.py` falls back to `DEMO_AFFECT_LEXICON` — a **small, hand-authored
affect word list written for this repo**. It is explicitly NOT the NRC lexicon
and is far smaller; it exists only so the deterministic pipeline and tests run
with zero external downloads. Emotion features computed with the fallback are
labeled `lexicon="demo-fallback"` in outputs so they are never mistaken for
NRC-derived numbers.
