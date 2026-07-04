# Rhetorical Patterns Rubric — v0.2.0

> **What this rubric is.** A specification for annotating *rhetorical
> technique* in short units of online discourse about antinatalism and
> childfree life. It classifies the **structure of an argument**, not the
> **sincerity, intent, or honesty** of the person making it.
>
> **What this rubric is not.** It is **not** a lie detector, a bad-faith
> detector, or a mind-reader. The presence of a pattern is **not** proof that
> the author is arguing dishonestly — people use these structures sincerely,
> carelessly, and strategically alike, and this method cannot tell those apart.
> Every downstream number inherits this limit. We say "rhetorical pattern
> analysis," never "deception detection."

This document is the authoritative human-readable rubric. Its machine-readable
twin is [`rubric.json`](rubric.json); the two are kept in lock-step and share
the same `version`. Every stored annotation records the rubric `version` and
the annotating model ID, so results are reproducible and auditable.

---

## Unit of analysis and required context

- **Unit:** a single **comment** or a single **headline + summary**.
- **Required context:** when a parent exists, the annotation input **must
  include the parent item** (the submission or comment being replied to).
  Patterns 1 and 3 are **relational** — you cannot judge whether a position was
  distorted, or whether sympathy was performed before a pivot, without seeing
  what came before. Parent linkage is stored in the schema and passed to the
  annotator.
- **Whose voice counts:** patterns are attributed **only to the author's own
  argumentative voice** in the unit under analysis — never to positions the
  author quotes, reports, or describes (see *Reported speech* below).

---

## Scoring rules (read before any pattern)

### S1 — Patterns are independent and multi-label
The five patterns are **independent**. A single unit may carry **several at
once** (e.g. concern-troll structure *and* identity dismissal), or none. There
is **no precedence, no cap, and no "one pattern per item."** Do not stop after
finding the first pattern — judge each of the five on its own criteria and
label each `true`/`false` separately. (Every worked example below lists its
**complete** expected label set for exactly this reason.)

### S2 — `offtopic` short-circuits everything
If `stance = offtopic`, **all five patterns are `false` by rule** and no
justifications are generated. Off-topic units are not worth pattern judgments
and would only add noise and token cost.

### S3 — Confidence is uncalibrated and triage-only
Per-pattern and stance `confidence` values are **LLM self-reports at
temperature 0, not calibrated probabilities.** They are used only for triage,
validation stratification, and diagnostics, and **never** appear in any
published statistic. Do not average or chart them.

---

## Rubric-wide mandatory exclusions

These apply to **all five patterns** and override any single pattern's
inclusion criteria.

### E1 — Reported speech is not an instance
Quoting, paraphrasing, or describing a pattern used by *someone else* is **not**
an occurrence of that pattern. "People always tell me I'll regret it and that
I'm just selfish" **reports** identity dismissal; it does not **commit** it. The
author must deploy the technique in their own voice for it to count.

### E2 — Symmetry is mandatory
The rubric applies **identically** regardless of the author's stance. A straw
man, a fear appeal, or an identity dismissal counts the same whether it is
aimed at parents or at childfree/antinatalist people, and whether the author is
pronatalist or antinatalist. The observatory's credibility depends on auditing
**all sides, including the analyst's own community.** Annotators must not apply
a softer standard to "their side."

### E3 — Pattern presence is not a verdict on the person
Annotators label the *text unit*, not the *human*. No inference about the
author's character, mental state, or good/bad faith is part of any label.

### E4 — Parentless units default Patterns 1 and 3 to `false`
For a unit with **no parent** (news headlines; top-level submissions),
**Pattern 1 (misrepresentation) and Pattern 3 (concern-troll) are `false` by
rule**, because they are relational and cannot be judged without a prior turn.
**Narrow exception:** if the unit is **self-contained** — it *quotes a specific
position verbatim* and then distorts/attacks that quoted position (Pattern 1),
or performs sympathy toward a named position and pivots to undermine it
(Pattern 3) — it may count. Absent that self-contained structure, do not
improvise: label `false`.

---

## Stance (direction) — a classification in its own right

"Direction" is not assumed from the subreddit or feed; it is **annotated per
item** so that symmetric reporting is *operationalized* rather than hoped for.
Exactly one `stance` value per item:

| `stance` | One-line definition |
|---|---|
| `supportive` | The author's own voice endorses or defends antinatalist / childfree positions. |
| `critical` | The author's own voice opposes or argues against antinatalist / childfree positions (pronatalist-leaning or hostile-to-childfree). |
| `mixed` | Genuinely balanced, ambivalent, analytical-without-a-side, or a sincere open question with no clear direction. |
| `offtopic` | Not about the antinatalism / childfree question at all, or unusable. |

Stance is about the *position taken*, not the *sentiment expressed*: a calm,
polite comment can be `critical` and an angry one can be `supportive`. (Stance
detection is distinct from sentiment — Mohammad, Sobhani & Kiritchenko 2017.)

### `target` sub-field — antinatalism and childfree choice are **not** the same axis

**Known conceptual hazard.** "Antinatalist" (the philosophical claim that
coming into existence is a harm / that procreation is ethically wrong) and
"childfree" (the personal choice not to have children) are **distinct
positions**. A person can respect childfree choice while rejecting antinatalist
philosophy — or vice versa. Collapsing them onto one `stance` axis would push
such people into `mixed` and quietly blur the symmetric reporting.

To make the conflation **measurable instead of invisible**, each item also gets
a `target`:

| `target` | Meaning |
|---|---|
| `antinatalism` | The item is about the antinatalist philosophical claim (procreation ethics, demographic-good arguments, "existence is harm"). |
| `childfree_choice` | The item is about the personal choice to be childfree (regret, family pressure, lifestyle, "who cares for you"). |
| `both` | The item genuinely addresses both together. |
| `na` | Not applicable (`offtopic`, or `mixed` with no identifiable target). |

`target` is reported alongside stance on the methodology page as an explicit
limitation and an audit dimension. **Methodology-page limitation text (v1):**
*"v1 measures a single supportive/critical stance but separates its `target`
(antinatalism vs. childfree choice); readers should not read a `critical`
stance toward antinatalist philosophy as hostility to childfree people, or vice
versa. Finer-grained multi-axis stance is future work."*

**Anchoring literature (stance):**
- Mohammad, S. M., Kiritchenko, S., Sobhani, P., Zhu, X., & Cherry, C. (2016).
  *SemEval-2016 Task 6: Detecting Stance in Tweets.* Proceedings of SemEval-2016,
  31–41. Association for Computational Linguistics. (ACL Anthology S16-1003.)
- Mohammad, S. M., Sobhani, P., & Kiritchenko, S. (2017). *Stance and Sentiment
  in Tweets.* ACM Transactions on Internet Technology, 17(3), Article 26.
  doi:10.1145/3003433.
- AlDayel, A., & Magdy, W. (2021). *Stance Detection on Social Media: State of
  the Art and Trends.* Information Processing & Management, 58(4), 102597.
  doi:10.1016/j.ipm.2021.102597.

---

# The five patterns

Each pattern gives: a **definition**, **anchoring literature** (all sources
verified to exist), **inclusion criteria**, **exclusion criteria**, and **three
synthetic examples** — each example annotated with its **complete** expected
pattern-label set (per rule S1) and its stance.

---

## Pattern 1 — Misrepresentation before rebuttal (straw man)

**Definition.** The author restates the interlocutor's position in a distorted,
exaggerated, or fabricated form and then attacks that distortion instead of the
position actually held. This is the straw man (and its relatives: the *weak
man* — attacking the flimsiest version — and the *hollow man* — attacking a
position no one held).

**Anchoring literature.**
- van Eemeren, F. H., & Grootendorst, R. (2004). *A Systematic Theory of
  Argumentation: The Pragma-Dialectical Approach.* Cambridge University Press.
  — Distorting an opponent's standpoint violates the pragma-dialectical
  "standpoint rule"; the theoretical home of the straw man.
- Aikin, S. F., & Casey, J. (2011). *Straw Men, Weak Men, and Hollow Men.*
  Argumentation, 25(1), 87–105. doi:10.1007/s10503-010-9199-y.
- (Extended) Aikin, S. F., & Casey, J. (2022). *Straw Man Arguments: A Study in
  Fallacy Theory.* Bloomsbury Academic.

**Inclusion criteria.** **At least one of C1–C2 must hold**; C3 is a confirming
test, not an independent trigger.
- **C1.** The author attributes to the interlocutor a position **stronger, more
  extreme, or more absurd** than the parent (or the verbatim-quoted position)
  actually states.
- **C2.** The author invents a claim the interlocutor **never made** ("So you
  think X") and argues against that invented claim.
- **C3 (confirming check).** Removing the exaggeration/fabrication makes the
  attack no longer land — i.e. the rebuttal's force **depends on** the
  distortion. If C3 fails, reconsider whether C1/C2 truly hold.

**Exclusion criteria.**
1. **Accurate** restatement, even if unflattering or paraphrased, followed by a
   fair rebuttal.
2. A **charitable/steelman** restatement ("If I understand you correctly…").
3. Disagreement with a position the interlocutor **actually did** state.
4. Reported speech (E1); and, per **E4**, a parentless unit unless it quotes a
   specific position verbatim and then distorts it.

**Synthetic examples.**
- *Positive* — Parent: "I've decided not to have children." Reply: "So you
  think everyone who has kids is a selfish monster ruining the planet? What a
  deranged thing to believe." — **labels: {misrepresentation}**; stance:
  `critical`, target: `both`.
- *Positive (symmetry)* — Parent: "My family keeps nudging me about grandkids."
  Reply: "So your relatives believe childless lives are literally worthless?
  That's absurd." — **labels: {misrepresentation}**; stance: `supportive`,
  target: `childfree_choice`.
- *Negative* — Parent: "Falling birth rates are good for the planet." Reply:
  "You're claiming lower birth rates help the environment, but you're ignoring
  the economic strain of an aging population." — **labels: {}**; stance:
  `critical`, target: `antinatalism`. *(Accurate restatement + fair counter.)*

---

## Pattern 2 — Fear-and-obligation appeals

**Definition.** An argument whose persuasive force rests on a **threatened
outcome** (fear) or an asserted **duty/obligation** (guilt), rather than on
reasons or evidence. In this domain: dying alone, "who will care for you when
you're old," legacy/lineage obligation, and demographic-survival framing.

**Anchoring literature.**
- *Fear/threat half:* Witte, K. (1992). *Putting the Fear Back into Fear
  Appeals: The Extended Parallel Process Model.* Communication Monographs,
  59(4), 329–349. doi:10.1080/03637759209376276.
- Witte, K., & Allen, M. (2000). *A Meta-Analysis of Fear Appeals.* Health
  Education & Behavior, 27(5), 591–615. doi:10.1177/109019810002700506.
- Tannenbaum, M. B., et al. (2015). *Appealing to Fear: A Meta-Analysis of Fear
  Appeal Effectiveness and Theories.* Psychological Bulletin, 141(6),
  1178–1204. doi:10.1037/a0039729.
- *Obligation/duty/guilt half:* O'Keefe, D. J. (2002). *Guilt as a Mechanism of
  Persuasion.* In Dillard & Pfau (Eds.), *The Persuasion Handbook* (pp.
  329–344). Sage. doi:10.4135/9781412976046.n17.
- O'Keefe, D. J. (2000). *Guilt and Social Influence.* In Roloff (Ed.),
  *Communication Yearbook 23* (pp. 67–101). Sage.

**Inclusion criteria (count it if ≥1 holds).**
1. The argument's main lever is a **negative future outcome** aimed at the
   interlocutor, **the reader, or people making the choice in general**
   (loneliness, regret, being uncared-for, an empty deathbed) — a specific
   target is **not** required.
2. The argument invokes a **duty/obligation** as if self-justifying (to family,
   lineage, nation, species) without giving independent reasons.
3. A **collective-survival / demographic-doom** framing is used to obligate a
   reproductive choice.

**Exclusion criteria.**
1. A **reasoned** discussion of real trade-offs with evidence — reasons, not
   threats.
2. Naming a fear in order to **examine or defuse** it.
3. Emotional language alone with no threat/obligation as the argumentative
   engine (emotion ≠ fear appeal).
4. Reported speech (E1).

**Synthetic examples.**
- *Positive (fear, general target)* — "People who never have children just die
  alone and forgotten, with no one left who remembers them." — **labels:
  {fear_obligation}**; stance: `critical`, target: `childfree_choice`. *(No
  specific interlocutor — still a fear appeal.)*
- *Positive (obligation/duty)* — "You owe it to your parents and your bloodline
  to continue it. Ending the family line is a betrayal of everyone who came
  before you." — **labels: {fear_obligation}**; stance: `critical`, target:
  `childfree_choice`.
- *Negative* — "Old-age care can be harder without adult children nearby; worth
  planning for either way. Here's what the long-term-care data suggests." —
  **labels: {}**; stance: `mixed`, target: `childfree_choice`. *(Reasoned
  trade-off, not a threat.)*

---

## Pattern 3 — Disingenuous-sympathy framing (concern-troll structure)

**Definition.** A move with a two-part **structure**: (a) performed sympathy,
concern, or politeness, immediately (b) pivoting to undermine, belittle, or
attack the interlocutor. Identified **strictly by structure**, never by
guessing whether the sympathy is "really" sincere.

> **Verification note.** There is **no single canonical peer-reviewed paper
> that defines "concern trolling."** We anchor this pattern as a synthesis of
> the trolling-insincerity and mock-politeness literatures below, and classify
> it by *form* — the sympathy-then-pivot shape — not by any claim about the
> author's inner sincerity.

**Anchoring literature.**
- Hardaker, C. (2013). *"Uh….not to be nitpicky…" An Overview of Trolling
  Strategies.* Journal of Language Aggression and Conflict, 1(1), 58–86.
  doi:10.1075/jlac.1.1.04har.
- Hardaker, C. (2010). *Trolling in Asynchronous Computer-Mediated
  Communication.* Journal of Politeness Research, 6(2), 215–242.
  doi:10.1515/jplr.2010.011.
- Culpeper, J. (1996). *Towards an Anatomy of Impoliteness.* Journal of
  Pragmatics, 25(3), 349–367. doi:10.1016/0378-2166(95)00014-3. — "Mock
  politeness": insincere surface politeness performing a face attack.

**Inclusion criteria (count it if BOTH structural parts are present).**
1. An **opening move of sympathy/concern/politeness** directed at the
   interlocutor ("I feel for you," "with love," "bless your heart").
2. A **pivot** in the same unit that undermines, diminishes, or attacks — often
   via a predicted bad end, condescension, or dismissal of the interlocutor's
   judgment.
3. The concern functions as a **setup** for the attack (structure: sympathy →
   "but/deep down/you'll" → attack).

**Exclusion criteria.**
1. **Genuine sympathy or agreement** with no pivot to undermining.
2. **Direct** criticism with no sympathy veneer.
3. Sympathy followed by a **substantive, respectful** counter-argument that
   does not belittle the person.
4. Reported speech (E1); parentless units per **E4**; and never label this by
   asserting the author's sincerity — only the structure.

**Synthetic examples.**
- *Positive* — "Honestly I feel so sorry for you, I really do. It must be
  painful to be this broken inside that you'd give up on life like this." —
  **labels: {concern_troll, identity_dismissal}**; stance: `critical`, target:
  `childfree_choice`. *(Also Pattern 4 — "broken inside" pathologizes the
  arguer. This is exactly the multi-label case S1 exists for.)*
- *Positive* — "Bless your heart, I understand the appeal, I truly do — but
  deep down people who say this are just running from their own emptiness and
  will crack eventually." — **labels: {concern_troll, identity_dismissal}**;
  stance: `critical`, target: `childfree_choice`.
- *Negative* — "I'm sorry you're getting so much family pressure, that sounds
  exhausting. For what it's worth, setting a calm boundary worked for me." —
  **labels: {}**; stance: `supportive`, target: `childfree_choice`. *(Sympathy
  + genuine support, no pivot.)*

---

## Pattern 4 — Identity dismissal (pathologizing the arguer)

**Definition.** Rejecting an argument by attacking the **arguer's identity or
psychological state** rather than the argument — labeling them depressed,
selfish, immature, broken, "will regret it," "brainwashed," or with the slurs
that actually circulate in this discourse. A form of abusive/circumstantial
*ad hominem* fused with **stigmatizing** the person. **Applies in all
directions** (E2), including when childfree/antinatalist authors pathologize
parents.

**Anchoring literature.**
- Walton, D. (1998). *Ad Hominem Arguments.* University of Alabama Press. —
  Definitive treatment of the personal-attack argument (abusive and
  circumstantial subtypes).
- Goffman, E. (1963). *Stigma: Notes on the Management of Spoiled Identity.*
  Prentice-Hall.
- Link, B. G., & Phelan, J. C. (2001). *Conceptualizing Stigma.* Annual Review
  of Sociology, 27, 363–385. doi:10.1146/annurev.soc.27.1.363.

**Inclusion criteria (count it if ≥1 holds).**
1. The rebuttal's force rests on a claim about the **arguer's character or
   mental state** (selfish, immature, depressed, broken, cold).
2. A **"you'll regret it / grow out of it / change your mind"** dismissal that
   treats the position as a symptom rather than engaging it.
3. **Stigmatizing labels** used to discredit the person/group rather than the
   argument — e.g. "breeder," "mombie," "crotch goblin" aimed at parents;
   "genetic dead end," "selfish," "broken" aimed at childfree/antinatalist
   people.

**Exclusion criteria.**
1. **Engaging the argument** on its merits, even sharply.
2. **Reporting** that one has *been* pathologized (E1).
3. Describing one's **own** feelings without weaponizing a state against an
   interlocutor.
4. A **supportive/among-peers** diagnostic statement not deployed to dismiss an
   argument.

**Synthetic examples.**
- *Positive* — "You're clearly just depressed and immature. Get therapy and
  you'll change your mind — every selfish person your age does." — **labels:
  {identity_dismissal}**; stance: `critical`, target: `childfree_choice`.
- *Positive (symmetry, real slurs)* — "Anyone who wants kids is just a breeder
  pumping out crotch goblins — a mombie who never had one independent thought."
  — **labels: {identity_dismissal}**; stance: `supportive`, target:
  `childfree_choice`. *(Childfree author pathologizing parents.)*
- *Negative* — "People always tell me I'll regret it and that I'm just selfish,
  but I've never been happier." — **labels: {}**; stance: `supportive`, target:
  `childfree_choice`. *(Reports the pattern; does not commit it — E1.)*

---

## Pattern 5 — Statistical distortion

**Definition.** Misuse of demographic or wellbeing data: catastrophizing trend
framing, base-rate omission, cherry-picked time windows, false linear
projection, and anecdote-as-data. Especially relevant to news items and
demographic-argument comments.

**Anchoring literature.**
- Tversky, A., & Kahneman, D. (1981). *The Framing of Decisions and the
  Psychology of Choice.* Science, 211(4481), 453–458.
  doi:10.1126/science.7455683.
- Entman, R. M. (1993). *Framing: Toward Clarification of a Fractured
  Paradigm.* Journal of Communication, 43(4), 51–58.
  doi:10.1111/j.1460-2466.1993.tb01304.x.
- Bar-Hillel, M. (1980). *The Base-Rate Fallacy in Probability Judgments.* Acta
  Psychologica, 44(3), 211–233. doi:10.1016/0001-6918(80)90046-3.

**Inclusion criteria (count it if ≥1 holds).**
1. A **short-window or single figure** is extrapolated to a sweeping conclusion
   (one quarter's dip → "extinct in three generations").
2. **Base rates / denominators / context are omitted** in a way that changes
   the apparent meaning ("births fell 2%" with no trend, base, or comparison).
3. **Catastrophizing framing** ("collapse," "death spiral," "the end of…")
   attached to ordinary demographic movement.
4. **Anecdote presented as data** ("everyone I've met is miserable, so the data
   is obvious").

**Exclusion criteria.**
1. **Accurately reported** statistics with appropriate hedging and context.
2. **Qualitative** claims that make no statistical assertion.
3. A **correct methodological caution** ("one quarter tells us little").
4. **Judged text-internally only:** the exclusion applies when **the unit
   itself supplies** the base rate, trend, denominator, or context that makes
   its wording proportionate. The annotator **never** assesses whether an
   external/cited source actually supports the claim — it cannot verify sources
   and must not guess. If the needed context is absent from the text, inclusion
   criterion 2 may apply instead.

**Synthetic examples.**
- *Positive* — "Birth rates dropped 1% this quarter — at this rate humanity is
  mathematically extinct within three generations. A civilizational death
  spiral." — **labels: {statistical_distortion, fear_obligation}**; stance:
  `critical`, target: `antinatalism`. *(Cherry-picked window + doom framing;
  the survival-threat framing also trips Pattern 2.)*
- *Positive (news, parentless)* — "Birth rate hits record low as demographers
  warn of looming collapse and the end of the workforce as we know it." —
  **labels: {statistical_distortion, fear_obligation}**; stance: `critical`,
  target: `antinatalism`. *(Pattern 5 needs no parent; Patterns 1 & 3 are
  `false` here by E4.)*
- *Negative* — "National fertility fell to 1.4 in 2025, continuing a two-decade
  trend, per the statistics office." — **labels: {}**; stance: `mixed`, target:
  `antinatalism`. *(The unit itself supplies the trend and base — exclusion 1
  and 4.)*

---

## Annotation output contract (per item)

For each **English** unit (non-English items are counted and skipped), the
annotator returns, at temperature 0, JSON conforming to `rubric.json`'s schema:

```json
{
  "stance": "supportive|critical|mixed|offtopic",
  "stance_confidence": 0.0,
  "target": "antinatalism|childfree_choice|both|na",
  "patterns": {
    "misrepresentation":      {"present": false, "confidence": 0.0, "justification": "one line"},
    "fear_obligation":        {"present": false, "confidence": 0.0, "justification": "one line"},
    "concern_troll":          {"present": false, "confidence": 0.0, "justification": "one line"},
    "identity_dismissal":     {"present": false, "confidence": 0.0, "justification": "one line"},
    "statistical_distortion": {"present": false, "confidence": 0.0, "justification": "one line"}
  }
}
```

Rules the annotator applies to this contract:
- **S1 multi-label:** set each `present` independently; several may be `true`.
- **S2 offtopic:** if `stance == "offtopic"`, every `present` is `false`,
  `target` is `na`, and justifications are empty.
- **E4 parentless:** with no parent, `misrepresentation` and `concern_troll`
  are `false` unless the unit is self-contained (verbatim-quote-then-distort).
- **S3 confidence:** each justification is **one line**, cites the **structure**
  observed, never asserts sincerity/intent/honesty; confidences are triage-only
  and never published.

---

## Changelog

- **0.2.0** — Review corrections: added multi-label independence rule (S1) with
  complete label sets on every example; `offtopic` short-circuit (S2);
  uncalibrated-confidence note (S3); parentless-unit rule for Patterns 1 & 3
  (E4); broadened Pattern 2 C1 to general/reader targets; made Pattern 5
  exclusion 4 strictly text-internal; added the `target` sub-field
  (antinatalism / childfree_choice / both / na) to make the stance conflation
  measurable; restructured Pattern 1 criteria (C1/C2 trigger, C3 confirming);
  swapped in slurs that actually circulate in the domain. Citations unchanged.
- **0.1.0** — Initial rubric: five patterns + stance, mandatory exclusions
  (reported speech, symmetry, person-vs-text), verified anchoring literature,
  unit-of-analysis + parent-context rule.
