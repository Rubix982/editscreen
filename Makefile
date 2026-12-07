# Development targets. `make` on its own lists them.
#
# There is no `make docs` target: the reference pages are generated into the
# site that publishes them, which lives in a different repository. The
# generator is documented in CONTRIBUTING.md.

.DEFAULT_GOAL := help
.PHONY: help install test style lint format build clean

help:  ## list these targets
	@grep -E '^[a-z-]+:.*?## .*$$' $(MAKEFILE_LIST) \
	  | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2}'

install:  ## install the package and its dev dependencies, editable
	pip install -e ".[dev]"

test:  ## run the suite, including the Usage:: examples
	pytest -q

style: format lint  ## format, then lint

format:  ## rewrite formatting in place
	ruff format src tests validation

lint:  ## report what formatting cannot fix
	ruff check src tests validation

build: clean  ## build the wheel and the sdist
	python -m build

clean:  ## empty dist/
	rm -rf dist build *.egg-info src/*.egg-info
