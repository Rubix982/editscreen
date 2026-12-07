# Contributing

Issues and pull requests are welcome. This file covers the one thing about this package that is not like other packages, and then the ordinary parts.

## The rule that is particular to a measurement instrument

**A change to a matcher invalidates every rate measured under the old one.** Not "makes them slightly different" — makes them incomparable. Rates from different matchers cannot be put in the same table, and a number whose matcher cannot be identified is not reproducible.

So if your change alters what any matcher decides, even for one item:

1. **Bump `MATCHER_VERSION`** in `src/editscreen/screen.py`. It is stamped onto every report for this reason.
2. **Re-run the validation** and say what moved. `validation/README.md` has the method; the labelled sets are in that directory.
3. **Say in the pull request which published rates change.** The README and `CHANGELOG.md` both quote measured figures.

Changing the subject-recovery rule in `adapters/ripple.py` has the same consequence under a different name: bump `RECOVERY_VERSION`. A recovery change moves verdicts *without touching a matcher*, so `MATCHER_VERSION` cannot signal it. That distinction cost this project a card to learn.

**A fix is never scored on the sample that produced it.** If you found a defect by reading one labelled draw, the measurement that shows your fix works has to come from a different draw. `validation/sample.py --exclude` exists for this.

## Examples in docstrings are tests

`Usage::` blocks run under `pytest --doctest-modules`, which is on by default. Nothing in this package needs a model, a key or a network, so every example can be executed — and one that stops being true fails the suite instead of quietly misleading a reader.

Write the example by running it, not from memory. Paste the real output.

## The ordinary parts

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
make test
```

- `make test` — the suite, including doctests
- `make style` — format and lint
- `make build` — the wheel and sdist
- `make clean` — empty `dist/`

Type annotations on every signature. They are the single source of truth for types, which is why docstrings carry `:param:` and `:return:` but not `:type:`.

CI runs the suite on Python 3.10 through 3.13, and separately checks that `import editscreen` works with nothing installed but the standard library. The package claims no dependencies; that claim is cheap to make and cheap to break.

## What is out of scope

This package screens evaluation items. It does not load models, compute gradients, apply edits, or score anyone's results — and it does not tell a user their number was inflated, because it never sees their numbers. A pull request heading in any of those directions is likely to be declined, so it is worth opening an issue first.

## Reporting a problem with conduct

Open a GitHub issue, or use GitHub's private vulnerability reporting for anything that should not be public. See `CODE_OF_CONDUCT.md`.
