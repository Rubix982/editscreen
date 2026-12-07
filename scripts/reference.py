#!/usr/bin/env python3
"""
editscreen reference extractor
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Turn the package's own docstrings into the JSON the documentation site
renders, so the reference cannot drift from the code it describes.

    python3 scripts/reference.py --out reference.json

WHY A DATA FILE AND NOT GENERATED MARKDOWN. The site that publishes this
has its own theme, and a page of someone else's generated Markdown inside
it reads as a transplant. Emitting data lets the site render the
reference the way it renders everything else, and lets a page add a
sentence the docstring should not carry.

WHAT IS AND IS NOT READ. Signatures come from `inspect`, so they are the
real ones including defaults and annotations -- there is no second copy
of a type to drift. Prose, `:param:`, `:return:`, `:raises:` and the
`Usage::` block are parsed out of the docstring. Anything else in the
docstring stays in the prose, deliberately: this package's docstrings
carry reasoning that no field name would hold.

- License: MIT
"""
from __future__ import annotations

import argparse
import importlib
import inspect
import json
import re
import sys
from pathlib import Path

MODULES = [
    "editscreen",
    "editscreen.types",
    "editscreen.screen",
    "editscreen.report",
    "editscreen.matchers",
    "editscreen.matchers.strict",
    "editscreen.matchers.alias",
    "editscreen.adapters",
    "editscreen.adapters.generic",
    "editscreen.adapters.mquake",
    "editscreen.adapters.ripple",
    "editscreen.cli",
]

_FIELD = re.compile(r"^:(param|return|returns|raises)(?:\s+([^:]+))?:\s*(.*)$")


def parse(doc: str | None) -> dict:
    """Split a docstring into prose, fields and the Usage:: block.

    :param doc: the raw docstring, or None.

    :return: `{"prose", "params", "returns", "raises", "usage"}`. Every
        key is always present, so a renderer never has to guard.

    Usage::

        >>> r = parse('''Summary.
        ...
        ...     :param x: what x is
        ...     :return: what comes back
        ...
        ...     Usage::
        ...
        ...         >>> 1 + 1
        ...         2
        ...     ''')
        >>> r["params"]
        [('x', 'what x is')]
        >>> r["returns"]
        'what comes back'
        >>> r["usage"]
        '>>> 1 + 1\\n2'
    """
    out = {"prose": "", "params": [], "returns": "", "raises": [], "usage": ""}
    if not doc:
        return out

    body, _, usage = inspect.cleandoc(doc).partition("Usage::")
    out["usage"] = inspect.cleandoc(usage).strip() if usage else ""

    prose: list[str] = []
    current: tuple[str, str] | None = None   # (kind, name) being continued
    buf: list[str] = []

    def flush() -> None:
        nonlocal current, buf
        if current is None:
            return
        kind, name = current
        text = " ".join(" ".join(buf).split())
        if kind == "param":
            out["params"].append((name, text))
        elif kind == "raises":
            out["raises"].append((name, text))
        else:
            out["returns"] = text
        current, buf = None, []

    for line in body.splitlines():
        m = _FIELD.match(line.strip())
        if m:
            flush()
            kind, name, rest = m.group(1), (m.group(2) or "").strip(), m.group(3)
            current = ("return" if kind.startswith("return") else kind, name)
            buf = [rest]
        elif current is not None and line.strip():
            buf.append(line.strip())
        elif current is not None:
            flush()
        else:
            prose.append(line)

    flush()
    out["prose"] = "\n".join(prose).strip()
    return out


def public(module) -> list[str]:
    """The names a reader of this module is meant to reach for.

    `__all__` when the module declares one; otherwise every name defined
    in that module itself, skipping underscored ones. Names imported from
    elsewhere are left to the module that defines them, so nothing is
    documented twice.

    :param module: an imported module.

    :return: the names, in definition order where possible.
    """
    if hasattr(module, "__all__"):
        return [n for n in module.__all__ if not n.startswith("_")]
    return [
        n for n, v in vars(module).items()
        if not n.startswith("_")
        and getattr(v, "__module__", None) == module.__name__
        and (inspect.isfunction(v) or inspect.isclass(v))
    ]


def describe(obj, name: str) -> dict:
    try:
        # `from __future__ import annotations` makes every annotation a
        # string, so inspect renders them quoted: `edit: 'Edit'`. The
        # quotes are an artifact of how the module is compiled, not part
        # of the signature a reader should see.
        sig = f"{name}{inspect.signature(obj)}".replace("'", "")
    except (TypeError, ValueError):
        sig = name
    entry = {"name": name, "signature": sig,
             "kind": "class" if inspect.isclass(obj) else "function",
             **parse(inspect.getdoc(obj))}
    if inspect.isclass(obj):
        entry["members"] = [
            describe(m, mn)
            for mn, m in vars(obj).items()
            if not mn.startswith("_") and inspect.getdoc(m)
            and (inspect.isfunction(m) or isinstance(m, property))
        ]
    return entry


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    import editscreen

    mods = []
    for dotted in MODULES:
        m = importlib.import_module(dotted)
        doc = parse(inspect.getdoc(m))
        entries, reexports = [], []
        for n in public(m):
            obj = getattr(m, n, None)
            if obj is None or not (inspect.isfunction(obj) or inspect.isclass(obj)):
                continue
            home = getattr(obj, "__module__", None)
            if home != dotted:
                # Defined elsewhere and re-exported here. The package root
                # exists so `from editscreen import screen` works; it is an
                # IMPORT SURFACE, not a second place things are defined.
                # Documenting the full entry under both reads as two
                # functions with one body, so the root gets an index of
                # names and where each lives, and nothing is said twice.
                if dotted == "editscreen":
                    summary = (parse(inspect.getdoc(obj))["prose"].split("\n")[0]
                               or "").strip()
                    reexports.append({"name": n, "defined_in": home,
                                      "summary": summary})
                continue
            entries.append(describe(obj, n))
        mods.append({"module": dotted, "summary": doc["prose"].split("\n")[0],
                     "prose": doc["prose"], "entries": entries,
                     "reexports": reexports})

    Path(a.out).write_text(json.dumps(
        {"package": "editscreen", "version": editscreen.__version__,
         "matcher_version": editscreen.MATCHER_VERSION, "modules": mods},
        indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    n = sum(len(m["entries"]) for m in mods)
    print(f"{a.out}: {len(mods)} modules, {n} entries, editscreen {editscreen.__version__}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
