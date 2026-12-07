"""
editscreen.matchers.strict
~~~~~~~~~~~~~~~~~~~~~~~~~~

Does the subject's own surface form occur in the probe?

The weakest claim the screen makes, and the one nobody can dispute. Its
rate is a LOWER BOUND on contamination: everything it finds is really
there, and it misses every item that names the subject some other way.
That asymmetry is why the headline number is built on this rule.

Known misses, stated rather than discovered later:
  - "Mackenzie" alone, when the subject is "Henry Mackenzie"  -> ALIAS
  - "The author of The Man of Feeling"                        -> IDENTIFIABLE
  - "he", after the subject is named in an earlier turn       -> neither

- License: MIT
"""

from __future__ import annotations

import re
import unicodedata

from ..types import Edit, Evidence

RULE = "strict.surface_form"


def normalise(text: str) -> str:
    """Casefold and strip accents, so Dvorak matches Dvořák.

    Deliberately does NOT strip punctuation or collapse whitespace: the
    span this returns has to index back into the caller's own string, and
    a normalisation that changes length makes that a lie.

    :param text: any string.

    :return: the casefolded, accent-stripped form -- or, when stripping
        would change the length, the casefolded original. Offsets are
        preserved either way.

    Usage::

        >>> from editscreen.matchers.strict import normalise
        >>> normalise("Dvo\u0159\u00e1k")
        'dvorak'
    """
    decomposed = unicodedata.normalize("NFKD", text)
    stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
    # NFKD can expand a character into several; only accept the rewrite
    # when offsets are preserved, otherwise fall back to the original.
    if len(stripped) != len(text):
        return text.casefold()
    return stripped.casefold()


def find(probe: str, needle: str) -> tuple[int, int] | None:
    """Locate `needle` in `probe` on word boundaries.

    Word boundaries matter: without them "Ann" matches inside "Announce"
    and the screen reports contamination that is not there. A false
    positive costs more here than a false negative, because the whole
    value of the strict level is that its findings are not arguable.

    :param probe: the text to search.
    :param needle: the string to look for.

    :return: `(start, end)` offsets into `probe`, or None. The offsets
        index the caller's own string, not the normalised one.

    Usage::

        >>> from editscreen.matchers.strict import find

        Accents on either side are no obstacle:

        >>> find("Antonin Dvorak was born", "Dvo\u0159\u00e1k")
        (8, 14)

        Word boundaries stop a name matching inside a longer word, which
        is the difference between a lower bound and a wrong number:

        >>> find("Announcement today", "Ann") is None
        True
    """
    if not needle.strip():
        return None
    pattern = r"(?<!\w)" + re.escape(normalise(needle)) + r"(?!\w)"
    m = re.search(pattern, normalise(probe))
    return (m.start(), m.end()) if m else None


def check(probe: str, edit: Edit) -> Evidence | None:
    """Does the probe contain the subject's own name, written out?

    :param probe: the evaluation item's question text.
    :param edit: the edit whose subject is being looked for.

    :return: evidence naming what matched and where, or None. None means
        this rule did not fire, not that the probe is clean -- the alias
        rule is asked next.

    Usage::

        >>> from editscreen import Edit
        >>> from editscreen.matchers.strict import check
        >>> check("Henry Mackenzie wrote", Edit(subject="Henry Mackenzie")).matched
        'Henry Mackenzie'

        A surname alone is not this rule's business:

        >>> check("Mackenzie wrote", Edit(subject="Henry Mackenzie")) is None
        True
    """
    span = find(probe, edit.subject)
    if span is None:
        return None
    return Evidence(rule=RULE, matched=probe[span[0]:span[1]], span=span)
