# Changelog

## 0.2.0a6 — 2026-12-07

Documentation only. No code changed, no rate moved, no matcher or recovery version moved.

- **The `ALIAS` level now has a rate measured under the rule this version ships: 92.6% [84.9, 100.0].** Thirty-six prompts 0.2.0a5 itself calls `ALIAS`, twelve per subset, labelled independently twice with **32 of 36 agreement**; the flag is right 95.3% [88.7, 100.0]. Per subset, twelve each: `recent` 91.7%, `random` 100.0%, `popular` 83.3%. **The split is quotable on RippleEdits for the first time**, with that figure attached rather than bare. The draw could not reuse the existing sample, which predates a5 and whose `random/ALIAS` stratum holds 4,489 items against a5's 1,598. `validation/README.md` has the method, the disagreements and the limits.
- **0.2.0a4's 20.3% and this 92.6% are not a paired comparison** — different draw, different rule, different items — so the jump is consistent with a5 having removed the earlier failures rather than a measurement of that fix. Every interval touches 100% at the top and bounds the rate from below only.

- **The README was advertising a gap that had been closed.** It said the validation labels "were produced by a model and the human agreement check is still outstanding". That check landed on 2026-11-24: **25 of 25 agreement on MQuAKE, 22 of 25 on RippleEdits**, thirty `STRICT` items across both with no disagreement between the two labellers and no error against either, and **35 of 39** and **36 of 39** on the two later paired draws. The weakest-sounding caveat in the package was describing a state it had left three weeks earlier.
- **The finding that the LEVEL fails where the flag does not was missing entirely.** On twelve blind RippleEdits items, alias precision is **100%** on all three subsets and the level is right **20.3% [6.2, 36.2]** — seven of twelve are `ALIAS` where the subject is named in full. Stated now, with the part that keeps it honest: **four of those seven were the trailing clause that 0.2.0a5 fixed, three are the wrong form of the name and are not fixed**, and the figure has not been re-measured since. So it is a floor on what 0.2.0a5 would score, not its number. Until it is re-measured, trust the flag and treat the RippleEdits `STRICT`/`ALIAS` split as unquotable. `report.ids()` is the flag and is unaffected.
- **The coverage cost is named, measured and attributed to one cause.** Of the **115** entries 0.2.0a5 drops against the earlier rule — 1 on `recent`, 94 on `random`, 20 on `popular` — **all 115 are the same case**: the entry materialises its subject only in a `Subject_Aliasing` prompt, which the canonical pick now ignores, so nothing is left to recover and the entry is skipped. That is the whole of the 0.1 / 4.9 / 2.3 point drop, and it is why `random` pays.
- **The wrong-form cause is recorded as fixed rather than standing, which is a correction to a draft of this entry.** It first read that the wrong form was "not fixed in 0.2.0a5". Checked against the corpus rather than against the note: on the three such items in the alias draw, 0.2.0a5 **picks the right form on one** (`St Illtyd's Motte`, where 0.2.0a4 took `St Illtyd Castle Mound`) **and declines to pick on two**, which drops those entries instead of mis-levelling them. None still mis-levels. The claim had been carried from the validation note without re-running the recovery.
- **"Which number to quote" now agrees with the above** rather than leaving a reader to join two sections: on RippleEdits the strict rate is a looser lower bound than on MQuAKE, where the subject is given rather than recovered, and the named-or-varied rate is the one that holds across recovery rules.

## 0.2.0a5 — 2026-12-06

The rule that picks the subject's name was the one deciding the rates.

- **The canonical subject is now read from the five non-aliasing test types.** `Subject_Aliasing` exists to state a subject's *other* names, so a pick taken across all six could crown an alias and then report that same aliasing prompt as naming the subject. Measured on **39 prompts where the two rules disagree**, labelled independently twice with **36 of 39 agreement**: the restricted pick is right **89.6%**, longest-wins-over-everything **1.9%**, a gap of **+87.7 points [68.6, 99.9]**. Every candidate is still passed on as an alias; only the pick narrowed. `RECOVERY_VERSION` is **0.4.0**.
- **A relative clause is prompt text and no longer survives into a name.** RippleEdits writes negated attributes inline — *"Dakhovskaya, which is not Russian, is …"* — and the longest candidate carried a clause for **577 of 3,818 entries (15.1%)**. None do now.
- **Those two are one change, because the first was invisible until the second landed.** Trimming alone does not beat the rule it replaced: on its own 43-item draw it scored **57.3% against 41.6%**, +15.7 points with an interval of **[−25.7, +54.5]** that contains zero. Trimming wins wherever it acts alone and loses `STRICT → ALIAS` fourteen to four, and **all eighteen items in that cell are the same mechanism** — removing the clause deletes the longest candidate, and longest-wins then reaches for whatever long name the entry carries. `Milana Vayntrub` became `Milana Aleksandrovna Vayntrub`; `Hulk` became `Robert Bruce Banner`. The probe names the short form, so the verdict was ALIAS: right by this package's own definition and useless to a reader.
- **RippleEdits rates, and every one of them moves.** Strict goes **0.7959 → 0.8454** on `recent`, **0.5190 → 0.7639** on `random`, **0.5641 → 0.7286** on `popular`, against the 0.2.0a4 figures. The named-or-varied rate goes **0.8981 → 0.8979**, **0.9016 → 0.9047**, **0.8510 → 0.8484**. So the split is rule-dependent and the union is not — now shown across three recovery rules rather than two.
- **The restriction is not free and both numbers are reported.** Entry coverage falls **0.1 / 4.9 / 2.3** points — 1, 94 and 20 entries. Module coverage reads **74.9% / 80.1% / 79.5%**, where 0.2.0a4 read 75.0 / 85.0 / 81.8. `random` pays for this and the figure is stated rather than buried.
- **What 89.6% is not.** It is measured on the **5,359 of 38,092** screened prompts where the two rules disagree. It says which rule is right there. It is **not** a corpus-wide precision figure for the restricted rule and must not be quoted as one.
- **No matcher changed.** `MATCHER_VERSION` is still `0.2.0` and every MQuAKE rate is untouched — MQuAKE hands the screen a subject string and has no recovery step. Both changes are to recovery, which is why `RECOVERY_VERSION` exists.
- **The two earlier recovery defects stay recorded and unfixed**: a title surviving as a derived variant, and a surname suppressed after a middle initial. The wrong-form case — `Philippine presidential election, 2022` against `2022 Philippine presidential election` — is a different rendering of the name rather than prompt text glued on, and neither change here touches it.
- Tests 44 → **48**, four of them pinning the canonical pick and none of which existed to catch it.


## 0.2.0a4 — 2026-11-24

The strict rule meets a benchmark that does not hand it the subject.

- **180 RippleEdits items labelled**, twenty from each of the three subsets crossed with the three verdicts. The strict rule's precision is **100% on all three** — `recent`, `random` and `popular` — and the derived-alias rule's is 95.0% [84.2, 100.0], 100%, 95.0% [84.2, 100.0]. Per subset and never pooled.
- **The recovery was never wrong about the entity.** A fifth label, `w`, meaning *the recovered subject is not this entry's subject*, was added for this draw and never used: across 166 distinct entries the longest-candidate rule named the right entity every time, adjudicated against the Wikidata QID the benchmark itself cites. It gets the *shape* of the string wrong instead — 28 of the 180 carried a trailing clause — which costs recall and cannot cost precision.
- So the advice to quote the strict rate now rests on two corpora, and the second recovers its subject rather than being handed it. `README.md` says so; it previously said the opposite was unknown.
- **Intervals now resample clusters, not rows.** Three MQuAKE questions share a case and dozens of RippleEdits prompts share an entry, and a bootstrap over rows treats those as independent draws. `sample.json` records a `cluster` per row and the scorer resamples those inside each stratum. **This supersedes two published intervals**: the held-out alias figure is 90.2% **[75.8, 100.0]**, not [80.5, 97.6], and the pre-fix one 57.1% **[42.4, 71.4]**, not [45.1, 69.0]. Neither point estimate moved and the two still do not overlap, so the 0.2.0a2 conclusion stands.
- `validation/sample.py` takes `--adapter`, and `validation/wikidata.py` resolves QIDs for adjudication only. Nothing in the package imports it; scoring reads its cache and never touches the network.
- **No matcher changed.** `MATCHER_VERSION` is still `0.2.0` and every rate from 0.2.0a3 is unchanged. Two new failure modes were found on this draw — a title surviving as a derived variant, and a surname suppressed when it follows a middle initial — and both are **recorded unfixed**, because a fix read off a sample cannot be scored on it.

## 0.2.0a3 — 2026-11-24

RippleEdits, and a reporting bug the adapter exposed.

- **RippleEdits adapter**: `editscreen random.json --adapter ripple`. The corpus names its subject by QID, so the label is read back out of the entry's own test prompts rather than resolved against a knowledge base. Coverage is **75.0% / 85.0% / 81.8%** on `recent` / `random` / `popular`, reported per subset because they differ by ten points. Unreadable entries are skipped and counted by `ripple.coverage(path)`; emitting them would report them CLEAN.
- **`Report.rate(level)` ran the wrong way.** It read `v.level >= level`, the enum's integer order, which made `rate(Level.STRICT)` return every non-clean item and `rate(Level.ALIAS)` return alias matches with the strict ones excluded. On RippleEdits it printed a field named `rate_strict` holding 0.898 when the strict rule's own rate was 0.796. It is now a cumulative that grows as the level loosens, which is what the ladder means. `ids()` and `by_test_type()` had the same comparison. The JSON field `rate_alias_or_above` becomes `rate_strict_or_alias`. **Any rate from 0.2.0a2 or earlier was the combined figure whatever it was labelled.**
- Tests pin both directions; 43 now, and the four that would have caught this did not exist.



## 0.2.0a2 — 2026-11-24

The matchers get measured, and one of them fails.

- 261 MQuAKE items labelled by hand against a stratified draw, in `validation/`. The strict rule's precision is **100%**, so the decision to build the headline on it holds. The derived-alias rule's was **57.1% [45.1, 69.0]** — it fired on a name reduced to a generic word ("country music" matching "a genre of music") and on the tail of somebody else's name ("Nicolae Ceausescu" when the edited subject was Elena).
- Both are fixed. On a **held-out** draw of 47 alias matches, disjoint from the labelled set and drawn after the fix was committed, the rule is right **90.2% [80.5, 97.6]**. Recall is unchanged.
- **Rates move, and `STRICT` rates do not.** Under 0.1.x the combined strict-plus-alias rate read 1.57% on MQuAKE-T and 67.79% on MQuAKE-CF-3k. Corrected, they are **0.82%** and **66.96%**. Strict alone was 0.37% and 65.41% before and after. A lower bound built on strict survived the correction; one built on strict plus alias did not, which is the argument for the headline being what it is.
- `screen_any` reports the strongest evidence rather than the numerically highest level, so a multi-edit verdict no longer depends on the order the edits arrive in.
- MQuAKE item ids are namespaced by source file. `case_id` restarts at 0 in each release, so `"1614:q1"` named a record in two different files.
- `MATCHER_VERSION` is `0.2.0`. **No rate from 0.1.x is comparable to one from this release.**

**Two known failure modes remain**, both found on the held-out set and left unfixed so that set stays usable: a given name shared with another person, and a brand two steps removed from the person it is named for. `validation/README.md` has both.

## 0.2.0a1 — 2026-11-23

MQuAKE, and the type change it forced.

- **Breaking.** `Item.edit` is now `Item.edits`, a tuple. Most MQuAKE cases edit two to four facts and then ask one question, so "does this probe identify the edited subject" has to become "does it identify ANY of them". Passing a bare `Edit` raises with instructions rather than failing obscurely.
- `screen_any(edits, probe)` flags the item if ANY edit matches, because a probe that names one of four edited subjects IS contaminated and reporting it clean would make the headline an under-count the caller cannot see. Where several match it reports the STRONGEST evidence, the lowest non-clean level. `screen(edit, probe)` is unchanged.
- The `Level` ladder is ordered by how far from the undeniable each level had to go, not by evidential strength. Reading it as strength made `screen_any` take the numeric maximum, which made its verdict depend on the order the edits arrived in — 36 of 9,000 MQuAKE-CF-3k items. The clean-vs-contaminated split was never affected and no recorded rate changes; the level was, and a level that moves when a list is reordered is not a measurement.
- MQuAKE adapter: `editscreen data.json --adapter mquake`. Reads all four released files — MQuAKE-CF, MQuAKE-CF-3k, its v2, MQuAKE-T — which share one record shape. Each of a case's three questions is screened separately; hop count is read off `orig.triples_labeled` rather than assumed, and is `None` rather than a guess when it cannot be read.
- Evidence on a multi-edit verdict names which edited subject fired.

`matcher_version` is `0.1.1`. The two matchers themselves are untouched, so every single-edit rate from 0.1.0a1 is reproduced exactly; the stamp moves because multi-edit screening no longer answers differently depending on input order.

- `validation/` now holds the machinery, though not yet the labels: `sample.py` draws a stratified sample across both MQuAKE variants and `score.py` reports precision and recall with bootstrap intervals, reweighted by the real stratum sizes. Its own README says what the set cannot establish, chiefly that recall on MQuAKE-T has a wide interval at any affordable sample size.

**Still not validated.** The labels are not filled in, so no measurement exists of how often the matchers are wrong, and no rate from this version should be quoted.

## 0.1.0a1 — 2026-11-23

First cut. The screen runs and its limits are stated.

- `screen(edit, probe)` returns a `Level`, not a boolean, with `Evidence` on every verdict including clean ones.
- `STRICT` (subject's own surface form) and `ALIAS` (name variant, supplied or derived) implemented. `IDENTIFIABLE` is not.
- `Report` stratifies by the benchmark's own declared test type, and returns item ids so a user can split their own results.
- `matcher_version` stamped on every report.
- Generic JSON adapter. No benchmark-specific adapters yet.
- Core has no dependencies outside the standard library; CI asserts it.

**Not validated.** No measurement exists of how often the matchers are wrong, so no rate from this version should be quoted.
