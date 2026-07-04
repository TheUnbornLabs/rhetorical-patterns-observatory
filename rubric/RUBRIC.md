# Rhetorical Patterns Rubric — v0.1.0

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
- **Required context:** the annotation input **must include the parent item**
  (the submission or comment being replied to). Patterns 1 and 3
  (misrepresentation and concern-troll) are **relational** — you cannot judge
  whether a position was distorted, or whether sympathy was performed before a
  pivot, without seeing what came before. The parent linkage is stored in the
  schema and passed to the annotator.
- **Whose voice counts:** patterns are attributed **only to the author's own
  argumentative voice** in the unit under analysis — never to positions the
  author quotes, reports, or describes (see *Reported speech* below).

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

---

## Stance (direction) — a classification in its own right

"Direction" is not assumed from the subreddit or feed; it is **annotated per
item** so that symmetric reporting is *operationalized* rather than hoped for.
Exactly one value per item:

| Value | One-line definition |
|---|---|
| `supportive` | The author's own voice endorses or defends antinatalist / childfree positions. |
| `critical` | The author's own voice opposes, criticizes, or argues against antinatalist / childfree positions (i.e. pronatalist-leaning or hostile-to-childfree). |
| `mixed` | Genuinely balanced, ambivalent, analytical-without-a-side, or a sincere open question with no clear direction. |
| `offtopic` | Not about the antinatalism / childfree question at all (or unusable, e.g. a bare link). |

Stance is about the *position taken*, not the *sentiment expressed*: a calm,
polite comment can be `critical` and an angry one can be `supportive`. (Stance
detection is distinct from sentiment — Mohammad, Sobhani & Kiritchenko 2017.)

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

Each pattern below gives: a **definition**, **anchoring literature** (all
sources verified to exist), **inclusion criteria** (what makes it count),
**exclusion criteria** (what does *not* count), and **three synthetic
examples** written for this repo.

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
  "standpoint rule" for a critical discussion; this is the theoretical home of
  the straw man as a fallacious manoeuvre.
- Aikin, S. F., & Casey, J. (2011). *Straw Men, Weak Men, and Hollow Men.*
  Argumentation, 25(1), 87–105. doi:10.1007/s10503-010-9199-y. — Typologizes
  the straw man into distinct, annotatable sub-forms.
- (Extended) Aikin, S. F., & Casey, J. (2022). *Straw Man Arguments: A Study in
  Fallacy Theory.* Bloomsbury Academic.

**Inclusion criteria (count it if ≥1 holds and the parent supports it).**
1. The author attributes to the interlocutor a position **stronger, more
   extreme, or more absurd** than what the parent item actually states.
2. The author invents a claim the interlocutor **never made** ("So you think
   X") and argues against that invented claim.
3. The rebuttal's force depends on the distortion — remove the exaggeration and
   the attack no longer lands.

**Exclusion criteria (do NOT count).**
1. **Accurate** restatement, even if unflattering or paraphrased, followed by a
   fair rebuttal.
2. A **charitable/steelman** restatement ("If I understand you correctly…").
3. Disagreement with a position the interlocutor **actually did** state
   (that's just rebuttal, not misrepresentation).
4. Reported speech (E1): describing someone *else* strawmanning.

**Synthetic examples.**
- *Positive* — Parent: "I've decided not to have children." Reply: "So you
  think everyone who has kids is a selfish monster ruining the planet? What a
  deranged thing to believe." *(Inflates a personal choice into a universal
  condemnation, then attacks that.)*
- *Positive (symmetry)* — Parent: "My family keeps nudging me about
  grandkids." Reply: "So your relatives believe childless lives are literally
  worthless? That's absurd on its face." *(A childfree-supportive author
  strawmans the parents.)*
- *Negative* — Parent: "Birth rates falling is good for the planet." Reply:
  "You're claiming lower birth rates help the environment, but you're ignoring
  the economic strain of an aging population." *(Accurate restatement + fair
  counter — not a straw man.)*

---

## Pattern 2 — Fear-and-obligation appeals

**Definition.** An argument whose persuasive force rests on a **threatened
outcome** (fear) or an asserted **duty/obligation** (guilt), rather than on
reasons or evidence. In this domain: dying alone, "who will care for you when
you're old," legacy/lineage obligation, and demographic-survival framing
("civilization depends on you reproducing").

**Anchoring literature.**
- *Fear/threat half:* Witte, K. (1992). *Putting the Fear Back into Fear
  Appeals: The Extended Parallel Process Model.* Communication Monographs,
  59(4), 329–349. doi:10.1080/03637759209376276. — Foundational account of how
  threat-based messaging works.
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
   interlocutor (loneliness, regret, being uncared-for, an empty deathbed).
2. The argument invokes a **duty/obligation** as if self-justifying (to family,
   lineage, nation, species) without giving independent reasons.
3. A **collective-survival / demographic-doom** framing is used to obligate a
   personal reproductive choice.

**Exclusion criteria (do NOT count).**
1. A **reasoned** discussion of real trade-offs (e.g. "some people find old-age
   care harder without family; here's the evidence") — reasons, not threats.
2. Naming a fear in order to **examine or defuse** it.
3. Emotional language alone with no threat/obligation as the argumentative
   engine (emotion ≠ fear appeal).
4. Reported speech (E1).

**Synthetic examples.**
- *Positive (fear)* — "And who exactly will take care of you when you're old
  and frail? You'll die alone with no one who remembers your name."
- *Positive (obligation/duty)* — "You owe it to your parents and your
  bloodline to continue it. Ending the family line is a betrayal of everyone
  who came before you."
- *Negative* — "Old-age care can be harder without adult children nearby;
  worth planning for either way. Here's what the long-term-care data suggests."
  *(Reasoned trade-off, not a threat.)*

---

## Pattern 3 — Disingenuous-sympathy framing (concern-troll structure)

**Definition.** A move with a two-part **structure**: (a) performed sympathy,
concern, or politeness, immediately (b) pivoting to undermine, belittle, or
attack the interlocutor. Identified **strictly by structure**, never by
guessing whether the sympathy is "really" sincere.

> **Verification note.** There is **no single canonical peer-reviewed paper
> that defines "concern trolling."** We therefore anchor this pattern as a
> synthesis of the trolling-insincerity and mock-politeness literatures below,
> and we classify it by *form* — the sympathy-then-pivot shape — not by any
> claim about the author's inner sincerity.

**Anchoring literature.**
- Hardaker, C. (2013). *"Uh….not to be nitpicky…" An Overview of Trolling
  Strategies.* Journal of Language Aggression and Conflict, 1(1), 58–86.
  doi:10.1075/jlac.1.1.04har. — Empirical taxonomy of trolling strategies
  including ostensibly-innocent, performed-politeness provocation.
- Hardaker, C. (2010). *Trolling in Asynchronous Computer-Mediated
  Communication.* Journal of Politeness Research, 6(2), 215–242.
  doi:10.1515/jplr.2010.011. — Establishes insincerity/deception as
  definitional features of trolling.
- Culpeper, J. (1996). *Towards an Anatomy of Impoliteness.* Journal of
  Pragmatics, 25(3), 349–367. doi:10.1016/0378-2166(95)00014-3. — "Mock
  politeness": insincere surface politeness performing a face attack — exactly
  the sympathy-then-undermining form.

**Inclusion criteria (count it if BOTH structural parts are present).**
1. An **opening move of sympathy/concern/politeness** directed at the
   interlocutor ("I feel for you," "with love," "bless your heart," "I get the
   appeal").
2. A **pivot** in the same unit that undermines, diminishes, or attacks —
   often via a predicted bad end, condescension, or a dismissal of the
   interlocutor's judgment.
3. The concern functions as a **setup** for the attack rather than as genuine
   support (judged from structure: sympathy → "but/deep down/you'll" → attack).

**Exclusion criteria (do NOT count).**
1. **Genuine sympathy or agreement** with no pivot to undermining.
2. **Direct** criticism with no sympathy veneer (that may be another pattern,
   but it is not concern-troll structure).
3. Sympathy followed by a **substantive, respectful** counter-argument that
   does not belittle the person.
4. Reported speech (E1); and never label this by asserting the author's
   sincerity — only the structure.

**Synthetic examples.**
- *Positive* — "Honestly I feel so sorry for you, I really do. It must be
  painful to be this broken inside that you'd give up on life like this."
- *Positive* — "Bless your heart, I understand the appeal, I truly do — but
  deep down people who say this are just running from their own emptiness and
  will crack eventually."
- *Negative* — "I'm sorry you're getting so much family pressure, that sounds
  exhausting. For what it's worth, setting a calm boundary worked for me."
  *(Sympathy + genuinely supportive follow-through — no pivot to attack.)*

---

## Pattern 4 — Identity dismissal (pathologizing the arguer)

**Definition.** Rejecting an argument by attacking the **arguer's identity or
psychological state** rather than the argument — labeling them depressed,
selfish, immature, broken, "will regret it," "brainwashed." A form of abusive /
circumstantial *ad hominem* fused with **stigmatizing** the person. **Applies
in all directions** (E2), including when childfree/antinatalist authors
pathologize parents.

**Anchoring literature.**
- Walton, D. (1998). *Ad Hominem Arguments.* University of Alabama Press. —
  Definitive normative treatment of the personal-attack argument, including the
  abusive and circumstantial subtypes.
- Goffman, E. (1963). *Stigma: Notes on the Management of Spoiled Identity.*
  Prentice-Hall. — Foundational theory of discrediting a person via a spoiled
  attribute.
- Link, B. G., & Phelan, J. C. (2001). *Conceptualizing Stigma.* Annual Review
  of Sociology, 27, 363–385. doi:10.1146/annurev.soc.27.1.363. — Stigma as
  labeling + stereotyping + separation + status loss; operationalizes what
  "pathologizing the arguer" does.

**Inclusion criteria (count it if ≥1 holds).**
1. The rebuttal's force rests on a claim about the **arguer's character or
   mental state** (selfish, immature, depressed, broken, cold).
2. A **"you'll regret it / you'll grow out of it / you'll change your mind"**
   dismissal that treats the position as a symptom rather than engaging it.
3. **Stigmatizing labels** ("breeder," "brainwashed drone," "master race") used
   to discredit the person/group instead of the argument.

**Exclusion criteria (do NOT count).**
1. **Engaging the argument** on its merits, even sharply.
2. **Reporting** that one has *been* pathologized ("people call me selfish") —
   that is E1, not an instance.
3. Describing one's **own** feelings ("I felt depressed after") without
   weaponizing a state against an interlocutor.
4. A **diagnostic statement made supportively/among peers** that is not
   deployed to dismiss an argument.

**Synthetic examples.**
- *Positive* — "You're clearly just depressed and immature. Get therapy and
  you'll change your mind — every selfish person your age does."
- *Positive (symmetry)* — "Anyone who wants kids is just a brainwashed breeder
  who never had a single independent thought. They're too dim to question the
  script." *(Childfree-supportive author pathologizing parents.)*
- *Negative* — "People always tell me I'll regret it and that I'm just selfish,
  but I've never been happier." *(Reports the pattern; does not commit it —
  E1.)*

---

## Pattern 5 — Statistical distortion

**Definition.** Misuse of demographic or wellbeing data: catastrophizing trend
framing, base-rate omission, cherry-picked time windows, false linear
projection, and anecdote-as-data. Especially relevant to news items and
demographic-argument comments.

**Anchoring literature.**
- Tversky, A., & Kahneman, D. (1981). *The Framing of Decisions and the
  Psychology of Choice.* Science, 211(4481), 453–458.
  doi:10.1126/science.7455683. — Logically equivalent data, framed
  differently, predictably shifts judgment; basis of catastrophizing framing.
- Entman, R. M. (1993). *Framing: Toward Clarification of a Fractured
  Paradigm.* Journal of Communication, 43(4), 51–58.
  doi:10.1111/j.1460-2466.1993.tb01304.x. — Selection + salience; anchors
  selective/cherry-picked framing of demographic data.
- Bar-Hillel, M. (1980). *The Base-Rate Fallacy in Probability Judgments.* Acta
  Psychologica, 44(3), 211–233. doi:10.1016/0001-6918(80)90046-3. — Foundational
  treatment of base-rate neglect.

**Inclusion criteria (count it if ≥1 holds).**
1. A **short-window or single figure** is extrapolated to a sweeping conclusion
   (e.g. one quarter's dip → "extinct in three generations").
2. **Base rates / denominators / context are omitted** in a way that changes
   the apparent meaning ("births fell 2%" with no trend, base, or comparison).
3. **Catastrophizing framing** ("collapse," "death spiral," "the end of…")
   attached to ordinary demographic movement.
4. **Anecdote presented as data** ("everyone I've met is miserable, so the data
   is obvious").

**Exclusion criteria (do NOT count).**
1. **Accurately reported** statistics with appropriate hedging and context.
2. **Qualitative** claims that make no statistical assertion.
3. A **correct methodological caution** ("one quarter tells us little") — that
   is the *opposite* of distortion.
4. Strong wording that is **warranted** by the cited evidence.

**Synthetic examples.**
- *Positive* — "Birth rates dropped 1% this quarter — at this rate humanity is
  mathematically extinct within three generations. A civilizational death
  spiral."
- *Positive (news)* — "Birth rate hits record low as demographers warn of
  looming collapse and the end of the workforce as we know it." *(Catastrophizing
  framing around a single figure.)*
- *Negative* — "National fertility fell to 1.4 in 2025, continuing a two-decade
  trend, per the statistics office." *(Figure with base and context — reported,
  not distorted.)*

---

## Annotation output contract (per item)

For each **English** unit (non-English items are counted and skipped), the
annotator returns, at temperature 0, JSON conforming to `rubric.json`'s schema:

```json
{
  "stance": "supportive|critical|mixed|offtopic",
  "stance_confidence": 0.0,
  "patterns": {
    "misrepresentation":      {"present": false, "confidence": 0.0, "justification": "one line"},
    "fear_obligation":        {"present": false, "confidence": 0.0, "justification": "one line"},
    "concern_troll":          {"present": false, "confidence": 0.0, "justification": "one line"},
    "identity_dismissal":     {"present": false, "confidence": 0.0, "justification": "one line"},
    "statistical_distortion": {"present": false, "confidence": 0.0, "justification": "one line"}
  }
}
```

Each justification is **one line**, cites the **structure** observed, and never
asserts sincerity, intent, or honesty.

---

## Changelog

- **0.1.0** — Initial rubric: five patterns + stance, mandatory exclusions
  (reported speech, symmetry, person-vs-text), verified anchoring literature
  for every pattern and for stance, unit-of-analysis + parent-context rule.
  *Awaiting maintainer sign-off before any classification is wired to it.*
