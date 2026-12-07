"""
editscreen.report
~~~~~~~~~~~~~~~~~

What a screened dataset adds up to.

The report deliberately does NOT compute a corrected accuracy. It cannot:
it never sees the user's scores. What it does is hand back the item ids,
so the user can split their own already-computed results and find out for
themselves. Stating which items cannot test propagation is a claim this
screen can support; stating that someone's number was inflated is not.

- License: MIT
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass

from .types import Item, Level, Verdict


@dataclass(frozen=True)
class Report:
    """Every (item, verdict) pair, and the matcher version that produced them.

    Built by `screen_items`; there is no reason to construct one directly.

    The version is carried rather than inferred because a rate from one
    matcher is not comparable to a rate from another, and a number whose
    matcher cannot be identified is not reproducible. The same discipline
    as recording a seed.

    Usage::

        >>> from editscreen import Edit, Item, screen_items
        >>> edit = Edit(subject="Henry Mackenzie")
        >>> report = screen_items([
        ...     Item(item_id="q1", edits=(edit,), probe="Henry Mackenzie was born in"),
        ... ])
        >>> report.matcher_version
        '0.2.0'
        >>> len(report)
        1
    """

    rows: tuple[tuple[Item, Verdict], ...]
    matcher_version: str

    def __len__(self) -> int:
        return len(self.rows)

    def rate(self, level: Level = Level.STRICT) -> float:
        """Fraction found by a rule NO LOOSER than `level`.

        The ladder runs by how far from the undeniable a level had to go,
        so this is a cumulative that grows as `level` loosens: `rate()` is
        the strict rule alone, `rate(Level.ALIAS)` adds name variants.
        Default is STRICT, because that is the number to quote when only
        one is quoted.

        It previously read `v.level >= level`, which is the same
        comparison written against the enum's integer order and means the
        opposite — `rate(Level.STRICT)` returned EVERY non-clean item and
        `rate(Level.ALIAS)` returned the alias matches on their own, with
        the strict ones excluded. On RippleEdits that printed a field
        named `rate_strict` carrying 0.898 when the strict rule's own rate
        was 0.796. The validation of 0.2.0a2 is what made the difference
        matter: strict is right every time and alias is right nine times
        in ten, so a figure that silently merges them cannot be quoted.

        :param level: the loosest rule to count. Defaults to STRICT, the
            number to quote when only one is quoted.

        :return: a fraction in [0, 1]. Zero for an empty report, which is
            an absence of items rather than an absence of contamination.

        Usage::

            >>> from editscreen import Edit, Item, Level, screen_items
            >>> edit = Edit(subject="Henry Mackenzie")
            >>> report = screen_items([
            ...     Item(item_id="q1", edits=(edit,), probe="Henry Mackenzie was born in"),
            ...     Item(item_id="q2", edits=(edit,), probe="Mackenzie was born in"),
            ...     Item(item_id="q3", edits=(edit,), probe="The novel was published in"),
            ... ])

            Strict alone -- one item of three names the subject outright:

            >>> round(report.rate(), 3)
            0.333

            Loosening to ALIAS is cumulative rather than exclusive: it ADDS
            the surname match to the strict one rather than replacing it.
            Reading it the other way is the bug described above.

            >>> round(report.rate(Level.ALIAS), 3)
            0.667
        """
        if not self.rows:
            return 0.0
        return sum(1 for _, v in self.rows
                   if v.level is not Level.CLEAN and v.level <= level) / len(self.rows)

    def counts(self) -> dict[Level, int]:
        """How many items landed at each level.

        Every level is present, including ones nothing reached, so a
        caller can index the result without guarding. IDENTIFIABLE is
        always zero in this version: it is not implemented, and reporting
        it as absent rather than omitting it is the honest shape.

        :return: a count per level, in ladder order.

        Usage::

            >>> from editscreen import Edit, Item, screen_items
            >>> edit = Edit(subject="Henry Mackenzie")
            >>> report = screen_items([
            ...     Item(item_id="q1", edits=(edit,), probe="Henry Mackenzie was born in"),
            ...     Item(item_id="q2", edits=(edit,), probe="The novel was published in"),
            ... ])
            >>> report.counts()
            {<Level.CLEAN: 0>: 1, <Level.STRICT: 1>: 1, <Level.ALIAS: 2>: 0, \
<Level.IDENTIFIABLE: 3>: 0}
        """
        c = Counter(v.level for _, v in self.rows)
        return {lv: c.get(lv, 0) for lv in Level}

    def by_test_type(self, level: Level = Level.STRICT) -> dict[str, tuple[int, int, float]]:
        """(hits, total, rate) per test type the benchmark declares.

        Stratified because the claim is never "this benchmark is dirty" —
        it is that items of a particular declared type cannot measure what
        that type is named after.

        :param level: the loosest rule to count, as in `rate`.

        :return: `{test_type: (hits, total, rate)}`, sorted by type. Items
            with no declared type collect under `'(unspecified)'` rather
            than being dropped.

        Usage::

            >>> from editscreen import Edit, Item, screen_items
            >>> edit = Edit(subject="Henry Mackenzie")
            >>> report = screen_items([
            ...     Item(item_id="q1", edits=(edit,), probe="Henry Mackenzie was born in",
            ...          test_type="one-hop"),
            ...     Item(item_id="q2", edits=(edit,), probe="Mackenzie was born in",
            ...          test_type="one-hop"),
            ...     Item(item_id="q3", edits=(edit,), probe="The novel was published in",
            ...          test_type="two-hop"),
            ... ])
            >>> report.by_test_type()
            {'one-hop': (1, 2, 0.5), 'two-hop': (0, 1, 0.0)}
        """
        buckets: dict[str, list[int]] = defaultdict(lambda: [0, 0])
        for item, v in self.rows:
            b = buckets[item.test_type or "(unspecified)"]
            b[1] += 1
            if v.level is not Level.CLEAN and v.level <= level:
                b[0] += 1
        return {k: (h, n, h / n if n else 0.0) for k, (h, n) in sorted(buckets.items())}

    def ids(self, level: Level = Level.STRICT, *, at_or_above: bool = True) -> tuple[str, ...]:
        """Item ids on one side of `level` — the most useful thing here.

        `at_or_above=False` gives the clean items, which is the set a user
        wants when recomputing their own score on items that could have
        measured something.

        :param level: the loosest rule to count as a hit, as in `rate`.
        :param at_or_above: True for the flagged items, False for the rest.

        :return: the item ids, in the order they were screened.

        Usage::

            >>> from editscreen import Edit, Item, screen_items
            >>> edit = Edit(subject="Henry Mackenzie")
            >>> report = screen_items([
            ...     Item(item_id="q1", edits=(edit,), probe="Henry Mackenzie was born in"),
            ...     Item(item_id="q2", edits=(edit,), probe="Mackenzie was born in"),
            ...     Item(item_id="q3", edits=(edit,), probe="The novel was published in"),
            ... ])

            The items that name the subject outright, and the rest:

            >>> report.ids()
            ('q1',)
            >>> report.ids(at_or_above=False)
            ('q2', 'q3')

            This is the most useful thing the report has, and it is
            deliberately all it gives: the package never sees your scores,
            so it hands back ids and you split your own results.
        """
        return tuple(
            item.item_id
            for item, v in self.rows
            if (v.level is not Level.CLEAN and v.level <= level) is at_or_above
        )

    def summary(self) -> str:
        """The report as printable text, with the caveats attached.

        The caveats are part of the output rather than the documentation
        on purpose. A rate pasted out of a terminal into a paper arrives
        without its limits unless the limits are printed beside it.

        :return: a multi-line string, including the per-test-type
            breakdown when more than one type is present.
        """
        c = self.counts()
        lines = [
            f"editscreen {self.matcher_version} — {len(self)} items",
            "",
            f"  {'CLEAN':<14}{c[Level.CLEAN]:>7}",
            f"  {'STRICT':<14}{c[Level.STRICT]:>7}   subject's own surface form in the probe",
            f"  {'ALIAS':<14}{c[Level.ALIAS]:>7}   a name variant only",
            "",
            f"  names the subject outright:      {self.rate(Level.STRICT):.1%}",
            f"  including name variants:         {self.rate(Level.ALIAS):.1%}",
            "",
            "  Quote the first. Measured on 441 hand-labelled items from",
            "  MQuAKE and RippleEdits, the strict rule has not yet been seen",
            "  to be wrong and the alias rule is right nine times in ten, so",
            "  the two are not worth merging into one number.",
            "",
            "  Neither is a bound on IDENTIFIABILITY. A probe that picks the",
            "  subject out by description without naming it reads CLEAN here.",
        ]
        by_type = self.by_test_type()
        if len(by_type) > 1:
            lines += ["", "  by declared test type:"]
            width = max(len(k) for k in by_type)
            lines += [f"    {k:<{width}}  {h:>5}/{n:<5} {r:>7.1%}"
                      for k, (h, n, r) in by_type.items()]
        return "\n".join(lines)
