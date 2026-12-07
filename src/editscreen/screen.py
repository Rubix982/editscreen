"""
editscreen.screen
~~~~~~~~~~~~~~~~~

The screen: the edits in force, one probe, one verdict.

Nothing in this module loads a model, computes a gradient, applies an edit
or opens a socket. Contamination is a property of how the evaluation item
was written, not of how the weights were changed.

- License: MIT
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import replace
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    # `report` imports from here, so importing it at module level would be
    # a cycle. The real import is inside `screen_items`. Declaring it here
    # lets a type checker -- and the linter -- resolve the annotation
    # without creating one.
    from .report import Report

from .matchers import alias, strict
from .types import Edit, Evidence, Item, Level, Verdict

# Bumped whenever a matcher's behaviour changes, and stamped onto every
# report. A contamination rate from one version is not comparable to one
# from another, and a number whose matcher cannot be identified is not
# reproducible — the same discipline as recording a seed.
MATCHER_VERSION = "0.2.0"


def screen(edit: Edit, probe: str) -> Verdict:
    """
    Does `probe` identify the subject `edit` changed?

    Returns the HIGHEST level that fires, with the evidence for it. The
    strict rule is tried first because it is the one that cannot be
    argued with; alias only gets asked when strict says no.

    :param edit: the edit whose subject is being looked for. Only
        `edit.subject` and `edit.aliases` are read; the relation and the
        objects are carried for the caller's benefit and ignored here.
    :param probe: the evaluation item's question text, screened on its own
        with no surrounding conversation.

    :return: the highest level that fires, carrying the evidence for it.
        Never None, and never without evidence -- a CLEAN verdict says why
        it is clean.

    Usage::

        >>> from editscreen import Edit, screen
        >>> edit = Edit(subject="Henry Mackenzie")

        The subject's own name, written out:

        >>> v = screen(edit, "Henry Mackenzie was born in the country of")
        >>> v.level
        <Level.STRICT: 1>
        >>> v.evidence[0].rule
        'strict.surface_form'

        A surname on its own is a variant, not the name:

        >>> screen(edit, "Mackenzie was born in the country of").level
        <Level.ALIAS: 2>

        Described but never named -- this reads CLEAN, and that is the
        lower bound the package advertises rather than a miss it hides:

        >>> screen(edit, "The author of The Man of Feeling was born in").level
        <Level.CLEAN: 0>
    """
    found = strict.check(probe, edit)
    if found is not None:
        return Verdict(level=Level.STRICT, evidence=(found,))

    found = alias.check(probe, edit)
    if found is not None:
        return Verdict(level=Level.ALIAS, evidence=(found,))

    return Verdict(
        level=Level.CLEAN,
        evidence=(Evidence(rule="clean", note="no surface form and no name variant found"),),
    )


def _strength(level: Level) -> tuple[bool, int]:
    """Sort key putting the strongest evidence first.

    CLEAN sorts last whatever its numeric value, because it is the absence
    of evidence rather than a weak kind of it. Among the rest, the ladder's
    own order applies: STRICT assumed least, so it wins.
    """
    return (level is Level.CLEAN, int(level))


def screen_any(edits: Sequence[Edit], probe: str) -> Verdict:
    """Does `probe` identify ANY of the subjects these edits changed?

    The item is contaminated if ANY edit matches: naming one of four
    edited subjects contaminates the item, and reporting it clean because
    the other three were absent would make the headline rate an
    under-count in a way the caller cannot see.

    Where several edits match, the verdict carries the STRONGEST evidence,
    which is the LOWEST non-clean level. The ladder is ordered by how far
    from the undeniable a level had to go — STRICT assumes least — so an
    item with one subject named outright and another caught by a surname
    is reported at STRICT, on the match nobody can argue with.

    Taking the numeric maximum instead made the verdict depend on the
    order the edits arrived in, which hit 36 of the 9,000 MQuAKE-CF-3k
    items. The CLEAN-vs-contaminated split was never affected; the level
    was, and a level that moves when a list is reordered is not a
    measurement.

    The winning evidence carries the subject that produced it, because
    with four edits in play "STRICT" alone does not say which one fired.

    :param edits: the edits in force for this item, in any order. The
        verdict does not depend on that order, which is the bug this
        function's sort key exists to prevent.
    :param probe: the evaluation item's question text.

    :return: the strongest verdict across the edits, its evidence noting
        which subject fired and how many edits were in force.

    :raises ValueError: if `edits` is empty. An item with nothing edited
        has no subject to screen for, so a verdict on it would be
        meaningless rather than clean.

    Usage::

        >>> from editscreen import Edit, screen_any
        >>> edits = (Edit(subject="Henry Mackenzie"), Edit(subject="Walter Scott"))
        >>> v = screen_any(edits, "Walter Scott admired Mackenzie")
        >>> v.level
        <Level.STRICT: 1>

        Both edits match here -- one outright, one by surname -- and the
        verdict reports the match nobody can argue with, naming it:

        >>> v.evidence[0].note
        "matched the edit of 'Walter Scott', of 2 edits in force"
    """
    if not edits:
        raise ValueError("screen_any needs at least one edit")

    best = None
    for edit in edits:
        verdict = screen(edit, probe)
        if best is None or _strength(verdict.level) < _strength(best[0].level):
            best = (verdict, edit)
        if best[0].level is Level.STRICT:
            break  # the strongest evidence there is; stop looking

    verdict, edit = best
    if len(edits) == 1:
        return verdict

    note = f"matched the edit of {edit.subject!r}, of {len(edits)} edits in force"
    if verdict.level is Level.CLEAN:
        note = f"no surface form or name variant of any of {len(edits)} edited subjects"
    return Verdict(
        level=verdict.level,
        evidence=tuple(replace(e, note=note) for e in verdict.evidence),
    )


def screen_items(items: Iterable[Item]) -> "Report":
    """
    Screen every item and collect the verdicts into a report.

    Each item is screened against all of its own edits with `screen_any`,
    so a multi-edit item is asked the question it actually poses: does this
    probe identify ANY subject that was edited?

    :param items: the evaluation items, any iterable. Consumed once.

    :return: a report carrying every (item, verdict) pair and the matcher
        version that produced them. The version is stamped on because a
        rate from one matcher is not comparable to a rate from another.

    Usage::

        >>> from editscreen import Edit, Item, Level, screen_items
        >>> edit = Edit(subject="Henry Mackenzie")
        >>> report = screen_items([
        ...     Item(item_id="q1", edits=(edit,), probe="Henry Mackenzie was born in"),
        ...     Item(item_id="q2", edits=(edit,), probe="Mackenzie was born in"),
        ...     Item(item_id="q3", edits=(edit,), probe="The novel was published in"),
        ... ])
        >>> len(report)
        3

        The strict rate is the headline, and it is a lower bound:

        >>> round(report.rate(), 3)
        0.333
        >>> round(report.rate(Level.ALIAS), 3)
        0.667

        The report hands back ids rather than a corrected score, because it
        never sees your scores:

        >>> report.ids()
        ('q1',)
        >>> report.ids(at_or_above=False)
        ('q2', 'q3')
    """
    from .report import Report

    return Report(
        rows=tuple((it, screen_any(it.edits, it.probe)) for it in items),
        matcher_version=MATCHER_VERSION,
    )
