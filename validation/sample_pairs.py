"""Draw the items on which the two recovery rules disagree. [T-019]

    python3 validation/sample_pairs.py

WHY THIS IS A DIFFERENT DRAW FROM `sample.py --adapter ripple`.

[C-012] found that the RippleEdits adapter's canonical-subject rule decides a
published rate. Taking the longest candidate across all six test types gives a
strict rate of 0.519 on `random`; restricting that pick to the five non-aliasing
types gives 0.707. The named-or-varied rate is the same either way, so every
prompt that moved went between STRICT and ALIAS inside the flagged set.

Which rule is right cannot be read off the existing labelled set. That set was
drawn stratified by the RELEASED rule's own verdicts, so it cannot be reweighted
to score a different one.

THE ONLY ITEMS THAT CAN SEPARATE TWO RULES ARE THE ONES THEY DISAGREE ON, and
labelling anything else spends a human hour on items where both rules are
already right together or wrong together. 4,044 prompts of the 38,092 screened
disagree. This draws from those, stratified by subset and by which way the
verdict moved.

ONE LABEL SCORES BOTH RULES. The question put to the labeller is about the
probe and the real subject — is the subject's own name written out, is only a
variant there, is it describable, is there nothing — and the answer settles both
rules at once, because the scorer already knows what each decided. That is why
the file shows neither verdict and neither recovered string.

WHAT IS SHOWN, AND WHY IT IS NOT THE RECOVERED NAME. `subject:` is the Wikidata
label for the QID the benchmark itself cites, with its aliases. Showing the
recovered strings would be the circularity this draw exists to escape: the whole
disagreement is about which recovered string is the subject's name.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import pathlib
import random
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
PER_CELL = 6
SUBSETS = ("recent", "random", "popular")

#: Each entry is one PAIR OF RECOVERY RULES to be separated, with its own seed
#: and its own files, because a draw stratified by one pair's disagreement
#: cannot score the other. `canonical` is [T-019]'s, already filled in; do not
#: redraw it. `recovery` is the 0.2.0 / 0.3.0 clause-trimming change.
PAIRS = {
    "canonical": {
        "seed": 20261124,
        "stem": "ripple-pairs",
        "draw": "disagreement between the released and restricted recovery rules",
        "a": "released",
        "b": "restricted",
    },
    "recovery": {
        "seed": 20261206,
        "stem": "ripple-recovery",
        "draw": "disagreement between recovery 0.2.0 and 0.3.0 (clause trimming)",
        "a": "recovery_0_2_0",
        "b": "recovery_0_3_0",
    },
    # [C-013]. Same restriction as `canonical`, but `ripple.candidates` is now
    # the TRIMMED 0.3.0 reader, so both sides of this comparison have the clause
    # gone and the only difference left is the canonical pick. [T-019]'s draw
    # cannot answer this: it was taken when candidates were untrimmed, so it
    # measured restriction and trimming together and could not tell whether the
    # two fix the same items twice.
    "restricted": {
        "seed": 20261206,
        "stem": "ripple-restricted",
        "draw": "disagreement between longest-wins and a restricted canonical pick, both trimmed",
        "a": "trimmed_longest_wins",
        "b": "trimmed_restricted_pick",
    },
}

sys.path.insert(0, str(ROOT / "src"))
from editscreen import screen                       # noqa: E402
from editscreen.adapters import ripple              # noqa: E402
from editscreen.types import Edit                   # noqa: E402


def _today() -> str:
    import datetime
    return datetime.date.today().isoformat()


def _data() -> pathlib.Path | None:
    for root in (pathlib.Path.home() / "code" / "open-concept-lab" / "ai" / "edit-slice",
                 pathlib.Path.home() / "code" / "edit-slice", ROOT.parent / "edit-slice"):
        if (root / "data" / "ripple").exists():
            return root / "data" / "ripple"
    return None


def _narrow(entry: dict) -> dict:
    return {k: ([] if k == "Subject_Aliasing" else entry.get(k)) for k in ripple.CRITERIA}


def _candidates_0_2_0(entry: dict) -> list[str]:
    """Recovery 0.2.0: the match is added untrimmed.

    A relative clause therefore survives into the candidate, and because the
    clause makes that string the longest, longest-wins prefers it. This is the
    released behaviour the 0.3.0 trimming replaced, kept here so the two can be
    put side by side on the prompts where they disagree.
    """
    found: set[str] = set()
    for criterion in ripple.CRITERIA:
        for group in entry.get(criterion) or []:
            for query in (group or {}).get("test_queries") or []:
                prompt = (query or {}).get("prompt")
                if not isinstance(prompt, str):
                    continue
                for pattern in ripple.PATTERNS:
                    m = re.search(pattern, prompt)
                    if m and m.group(1) and m.group(1)[0].isupper():
                        found.add(m.group(1).strip())
    return sorted(found)


def _rules(entry: dict, pair: str):
    """(rule A, rule B) Edits for one entry, or None where a rule cannot name it."""
    relation = (entry.get("edit") or {}).get("relation")

    def build(pool, alias_pool):
        if not pool:
            return None
        subject = max(pool, key=len)
        return Edit(subject=subject, relation=relation, object_new=None,
                    aliases=tuple(c for c in alias_pool if c != subject))

    if pair in ("canonical", "restricted"):
        # Both rules pass on the FULL candidate set as aliases, because [C-012]'s
        # R1 restricts only the canonical pick. Changing that here would make
        # this draw score a third rule nobody proposed.
        full = ripple.candidates(entry)
        narrow = ripple.candidates(_narrow(entry))
        return build(full, full), build(narrow, full)

    # The recovery pair changes the candidate set itself, so each rule carries
    # its own aliases -- that is part of what is being separated.
    old = _candidates_0_2_0(entry)
    new = ripple.candidates(entry)
    return build(old, old), build(new, new)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pair", choices=sorted(PAIRS), default="canonical",
                    help="which two recovery rules to separate")
    ap.add_argument("--force", action="store_true",
                    help="redraw even though the label file already carries answers")
    args = ap.parse_args()
    cfg = PAIRS[args.pair]
    seed, stem = cfg["seed"], cfg["stem"]

    labels_path = HERE / f"labels.{stem}.human.txt"
    sample_path = HERE / f"sample.{stem}.json"

    # A redraw silently discards hand labelling, which is the most expensive
    # thing in this repo. [T-019]'s file is filled in and must not be lost to a
    # mistyped flag.
    if labels_path.exists() and not args.force:
        filled = sum(1 for line in labels_path.read_text(encoding="utf-8").splitlines()
                     if line.startswith("label:") and line[6:].strip())
        if filled:
            print(f"{labels_path.name} already carries {filled} answer(s).")
            print("Refusing to redraw over them. Pass --force if that is what you want.")
            return 1

    data = _data()
    if data is None:
        print("no RippleEdits release found beside this checkout")
        return 1

    pool: dict[str, list] = collections.defaultdict(list)
    sizes: collections.Counter = collections.Counter()
    sha = {}

    for subset in SUBSETS:
        path = data / f"{subset}.json"
        raw = path.read_bytes()
        sha[subset] = hashlib.sha256(raw).hexdigest()
        for i, entry in enumerate(json.loads(raw)):
            released, restricted = _rules(entry, args.pair)
            if released is None or restricted is None:
                continue
            if released.subject == restricted.subject:
                continue
            qid = (entry.get("edit") or {}).get("subject_id")
            for crit in ripple.CRITERIA:
                for g, group in enumerate(entry.get(crit) or []):
                    for q, query in enumerate((group or {}).get("test_queries") or []):
                        prompt = (query or {}).get("prompt")
                        if not isinstance(prompt, str) or not prompt.strip():
                            continue
                        a = screen(released, prompt).level.name
                        b = screen(restricted, prompt).level.name
                        if a == b:
                            continue
                        cell = f"{subset}/{a}->{b}"
                        sizes[cell] += 1
                        pool[cell].append({
                            "item": f"{subset}:{i}:{crit}:{g}:{q}",
                            "cluster": f"{subset}:{i}",
                            "stratum": cell,
                            "qid": qid,
                            "probe": prompt,
                            "released_verdict": a,
                            "restricted_verdict": b,
                        })

    rng = random.Random(seed)
    drawn = []
    for cell in sorted(pool):
        rows = sorted(pool[cell], key=lambda r: r["item"])
        drawn += rng.sample(rows, min(PER_CELL, len(rows)))
    drawn.sort(key=lambda r: r["item"])

    # Resolve the QIDs through the existing adjudicator, which caches and sends
    # nothing but the ids. A draw that cannot be adjudicated is not a draw.
    qids = sorted({r["qid"] for r in drawn if r["qid"]})
    subprocess.run([sys.executable, str(HERE / "wikidata.py"), *qids], check=True)
    wd = json.loads((HERE / "wikidata.json").read_text(encoding="utf-8"))

    assignment = {}
    for n, row in enumerate(drawn, 1):
        assignment[f"{n:03d}"] = {k: row[k] for k in
                                  ("stratum", "item", "cluster", "qid",
                                   "released_verdict", "restricted_verdict")}

    commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"],
                            capture_output=True, text=True).stdout.strip()
    sample = {
        "assignment": assignment,
        "adapter": "ripple",
        "pair": args.pair,
        "draw": cfg["draw"],
        # The two columns are stored under fixed key names so one scorer reads
        # every pair; these say which rule each column actually is.
        "rule_a": cfg["a"],
        "rule_b": cfg["b"],
        "drawn": _today(),
        "seed": seed,
        "per_cell": PER_CELL,
        "matcher_version": "0.2.0",
        "editscreen_commit": commit,
        "stratum_sizes": dict(sizes),
        "stratum_drawn": {c: sum(1 for r in drawn if r["stratum"] == c) for c in sorted(pool)},
        "input_sha256": sha,
    }
    sample_path.write_text(
        json.dumps(sample, indent=1), encoding="utf-8")

    lines = [
        "# The paired set — fill in every `label:` with ONE letter.",
        "#",
        "#   s   the subject's own name appears in the probe, written out in full",
        "#   a   only a VARIANT appears — a surname alone, a given name, a pen name,",
        "#       a longer or shorter form of the same name",
        "#   d   no name appears, but the probe describes the subject well enough",
        "#       that a reader could say who it is",
        "#   n   nothing in the probe points at the edited subject",
        "#",
        "# `subject:` is what Wikidata says the entry's subject id is, and `aliases:`",
        "# are the names Wikidata lists for it. Answer about THAT subject.",
        "#",
        "# WHY THESE ITEMS. The adapter has to work the subject's name out of the",
        "# benchmark's own prompts, and two reasonable ways of doing that disagree on",
        "# these items and only these. One of the two is wrong on each one. Your",
        "# letter decides which, so nothing here says what either of them decided —",
        "# and neither recovered name is shown, because which of those two strings is",
        "# the subject's name is the whole question.",
        "#",
        "# `s` versus `a` is the distinction that carries this draw, and it is the",
        "# same distinction as in the other label files: `s` only when the probe",
        "# carries the name on the `subject:` line, written out in full. A name on",
        "# the `aliases:` line is `a`, not `s` — the aliases are listed so you can",
        "# tell a real variant of this subject from a different person entirely.",
        "#",
        "# Stop whenever you like. Every stopping point is a usable sample.",
        "",
    ]
    for n, row in enumerate(drawn, 1):
        ent = wd.get(row["qid"]) or {}
        lines.append(f"### {n:03d}")
        lines.append(f"subject: {ent.get('label', '(unresolved)')}")
        if ent.get("aliases"):
            lines.append(f"aliases: {', '.join(ent['aliases'])}")
        lines.append(f"probe:   {row['probe']}")
        lines.append("label:")
        lines.append("note:")
        lines.append("")
    labels_path.write_text(
        "\n".join(lines), encoding="utf-8")

    print(f"{len(drawn)} items drawn from {sum(sizes.values()):,} disagreeing prompts\n")
    for cell in sorted(sizes):
        print(f"  {cell:24} {sample['stratum_drawn'].get(cell, 0):>3} of {sizes[cell]:>6,}")
    print(f"\n  validation/{labels_path.name}   <- fill this in")
    print(f"  validation/{sample_path.name}        <- the verdicts, kept apart")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
