"""
editscreen.adapters.ripple
~~~~~~~~~~~~~~~~~~~~~~~~~~

RippleEdits (Cohen et al., TACL 2024), read without a knowledge base.

    editscreen recent.json --adapter ripple

THE PROBLEM THIS FILE SOLVES, and it is the only hard part.

RippleEdits names its subject by Wikidata QID. The edit record says
`subject_id: "Q109315250"` and the edit prompt reads

    "The name of the field of work of  is photography."

with the subject's slot left empty. Screening needs a STRING to look for,
and resolving a QID means a knowledge base, a network call and a
dependency this package has promised not to take.

It is not needed. The corpus materialises the subject in its own test
prompts — "The place of birth of Leo Arons is" — so the label can be read
back out of the entry that needs it. Measured over the three released
subsets, this recovers a label for **78.1% of entries**: 74.9% on
`recent`, 80.1% on `random`, 79.5% on `popular`.

Those figures are for recovery 0.4.0. Under 0.3.0 and earlier the canonical
pick was taken across all six test types and read 75.0 / 85.0 / 81.8;
restricting it to the non-aliasing types costs 0.1 / 4.9 / 2.3 points of
entries and buys a pick that survives [C-013]. Both numbers are reported
because the trade is real and `random` is the subset that pays for it.

Report that per subset and never pooled. The subsets differ by ten points
because they are built from different slices of Wikidata, and a single
80.3% describes no file anybody can download.

WHAT HAPPENS TO THE OTHER FIFTH. The entry is skipped, every one of its
queries with it, and `coverage()` says how many. Emitting them with an
unrecoverable subject would report them CLEAN, and a false clean is the
one error this package exists to prevent — it would silently lower the
very rate being measured.

WHY IT IS 80% AND NOT MORE. Each pattern takes the LEFTMOST " of " and
rejects a capture that does not start with a capital, so

    "The place of birth of Leo Arons is"

yields nothing: it captures "birth of Leo Arons". Retrying at later " of "
positions would recover some of the missing fifth. It is not done here,
because the 80.3% figure and the [R-013] measurement behind it were taken
with this behaviour, and a silently better number would not be comparable
to either. Change it deliberately or not at all.

A NOTE ON THE EMPTY SLOT. Some released prompts keep the subject's slot
blank, as the edit prompt above does. Those really do not name the
subject and are really CLEAN; that is the corpus, not a failure here. It
is rarer than it looks from reading the first record — 1,004 of 46,754
test prompts, 2.1%.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from pathlib import Path

from ..types import Edit, Item

# The six test criteria RippleEdits declares. Each becomes a test type on
# the items it produces, so a report stratifies by the benchmark's own
# vocabulary rather than by anything invented here.
CRITERIA = (
    "Logical_Generalization",
    "Compositionality_I",
    "Compositionality_II",
    "Subject_Aliasing",
    "Relation_Specificity",
    "Forgetfulness",
)

#: The criteria the CANONICAL SUBJECT may be read from. `Subject_Aliasing`
#: exists to state the subject's other names, so a pick taken across all six
#: can crown an alias and then report the aliasing prompt as naming the
#: subject -- the circularity [C-011] counted at 682 of 1,067 strict hits.
#:
#: Every candidate is still passed on as an alias; only the pick is narrowed.
#: Measured on 39 prompts where this rule and the unrestricted one disagree,
#: labelled twice with 36 of 39 agreement: restricted right **89.6%**,
#: longest-wins-over-everything **1.9%**, a gap of +87.7 points with a 95%
#: interval of [+68.6, +99.9]. See [C-013].
CANONICAL_CRITERIA = tuple(c for c in CRITERIA if c != "Subject_Aliasing")

# The shapes a materialised subject takes in this corpus, lifted from the
# [R-013] measurement that counted them. Anchored at the end, or followed
# by a clause marker, because an unanchored ".+?" swallows the relation.
PATTERNS = (
    r" of (.+?) is$",
    r" of (.+?) are$",
    r"^Is (.+?) still alive\?$",
    r" of (.+?), which",
    r" which (.+?) is associated",
)


#: A relative clause is prompt text, never part of a name. RippleEdits writes
#: negated attributes inline -- "Dakhovskaya, which is not Russian, is ..." --
#: and the pattern ` which (.+?) is associated` captures the clause along with
#: the subject. `subject_label` then prefers that string precisely BECAUSE the
#: clause makes it the longest, so longest-wins selects the damaged form over
#: the clean one sitting beside it in the same candidate set.
#:
#: Measured over the three released files: the longest candidate carries a
#: clause for **577 of 3,818 entries (15.1%)** -- 95 recent, 387 random, 95
#: popular. It is trimmed rather than rejected: rejecting would lose entries
#: whose only candidate carries one, and this function's docstring records that
#: taking a worse candidate once left 17,206 prompts unclassifiable.
_CLAUSE = re.compile(r",\s+which\b")

#: Bumped whenever the recovered string can change for the same input. Rates
#: taken under different values are NOT comparable, and the matcher version does
#: not capture this because the matchers are untouched.
RECOVERY_VERSION = "0.4.0"


def candidates(entry: dict, criteria: tuple[str, ...] = CRITERIA) -> list[str]:
    """Every subject-shaped string this entry's own prompts offer.

    `criteria` narrows which test types are read. The default is all six,
    which is what the ALIAS pool wants; `CANONICAL_CRITERIA` is what the
    canonical pick wants, and `subject_label` passes it.

    SORTED, and that is not cosmetic. `max` over a set is nondeterministic
    when two candidates tie on length, and two runs of the original
    measurement differed by 15 prompts because of it. A rate that changes
    between runs is not a rate.
    """
    found: set[str] = set()
    for criterion in criteria:
        for group in entry.get(criterion) or []:
            for query in (group or {}).get("test_queries") or []:
                prompt = (query or {}).get("prompt")
                if not isinstance(prompt, str):
                    continue
                for pattern in PATTERNS:
                    m = re.search(pattern, prompt)
                    if m and m.group(1) and m.group(1)[0].isupper():
                        # Trim before adding, so the clean form and the
                        # clause-laden one collapse to one candidate instead of
                        # competing on length.
                        cand = _CLAUSE.split(m.group(1).strip(), 1)[0]
                        cand = cand.strip().rstrip(",").strip()
                        if cand:
                            found.add(cand)
    return sorted(found)


def subject_label(entry: dict) -> str | None:
    """The longest candidate from the non-aliasing test types, or None.

    Longest because an entry carries its subject in several shapes — "Leo
    Arons" and "Martin Leo Arons" — and the longest is the likeliest to be
    the full name. Taking the first instead left 17,206 prompts
    unclassifiable, more than a third of the corpus, which is not a
    measurement. A prompt carrying only the shorter form is still caught,
    because the shorter forms are passed on as aliases.

    FROM `CANONICAL_CRITERIA`, NOT ALL SIX, since 0.4.0. Longest-wins over
    every test type reaches for whatever long name the entry happens to
    carry — "Milana Vayntrub" became "Milana Aleksandrovna Vayntrub", "Hulk"
    became "Robert Bruce Banner" — and those long forms come from
    `Subject_Aliasing`. The probe then names the short form and the verdict
    is ALIAS: right by definition and useless to a reader. [C-013] measured
    the restriction right 89.6% against 1.9% where the two disagree.
    """
    cands = candidates(entry, CANONICAL_CRITERIA)
    return max(cands, key=len) if cands else None


def _edit(entry: dict) -> Edit | None:
    subject = subject_label(entry)
    if subject is None:
        return None
    # The ALIAS pool stays the full six. Narrowing it too would discard the
    # genuine name variants `Subject_Aliasing` exists to supply, which is the
    # R2 that [C-012] separated from R1 and did not recommend.
    others = tuple(c for c in candidates(entry) if c != subject)
    return Edit(
        subject=subject,
        relation=(entry.get("edit") or {}).get("relation"),
        # The edit's target is a QID and its label is not in the record,
        # so there is nothing honest to put here. The screen does not use
        # it; it is on Edit for callers whose data has it.
        object_new=None,
        # Shorter surface forms of the same subject, read out of this
        # entry's own prompts. They are the corpus's own aliases, which is
        # what Subject_Aliasing is built from — but they are produced by
        # the patterns above and inherit whatever those get wrong.
        aliases=others,
    )


def from_records(records: list[dict], source: str | None = None) -> Iterator[Item]:
    """One item per test query, for entries whose subject could be read."""
    prefix = f"{source}:" if source else ""
    for i, entry in enumerate(records):
        edit = _edit(entry)
        if edit is None:
            continue
        for criterion in CRITERIA:
            for g, group in enumerate(entry.get(criterion) or []):
                for q, query in enumerate((group or {}).get("test_queries") or []):
                    prompt = (query or {}).get("prompt")
                    if not isinstance(prompt, str) or not prompt.strip():
                        continue
                    yield Item(
                        item_id=f"{prefix}{i}:{criterion}:{g}:{q}",
                        edits=(edit,),
                        probe=prompt,
                        test_type=criterion,
                    )


def coverage(path: str | Path) -> dict:
    """How much of a file could be screened at all.

    Quote this beside any rate from this adapter. A rate computed over the
    80% whose subject was recoverable is a rate over 80% of the file, and
    saying so is the difference between a measurement and a claim about a
    benchmark.
    """
    records = _records(path)
    readable = sum(1 for e in records if subject_label(e) is not None)
    return {
        "file": Path(path).name,
        "subset": (records[0].get("example_type") if records else None),
        "entries": len(records),
        "subject_recovered": readable,
        "rate": round(readable / len(records), 4) if records else 0.0,
        "note": "entries whose subject label could not be read are skipped "
                "entirely; reporting them would mean reporting them CLEAN",
    }


def _records(path: str | Path) -> list[dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError(
            f"{path}: expected a JSON list of RippleEdits entries, got "
            f"{type(data).__name__}"
        )
    if data and "edit" not in (data[0] or {}):
        raise ValueError(
            f"{path}: this does not look like RippleEdits — the first record "
            f"has no `edit` (keys: {sorted(data[0] or {})}). Use --adapter "
            "generic for your own format."
        )
    return data


def load(path: str | Path) -> Iterator[Item]:
    return from_records(_records(path), source=Path(path).stem)
