# Contributing

Contributions to `asciiunits-py` are welcome.

## Development

The package is a PyO3 extension built with [maturin](https://www.maturin.rs):

```sh
python -m venv .venv && . .venv/bin/activate
python -m pip install "maturin>=1.5,<2.0"
maturin build --release --locked --out dist
python -m pip install dist/asciiunits-*.whl
```

The tests replay the shared corpus from `unitsml/asciiunits-testsuite` at the
commit in `tests/corpus-pin.json`; set `ASCIIUNITS_TESTSUITE` to a checkout of
that commit before running them:

```sh
ASCIIUNITS_TESTSUITE=/path/to/asciiunits-testsuite \
  python -m unittest discover -s tests -p 'test_installed.py' -v
```

`python scripts/check_provenance.py` checks the provenance manifests, corpus
pin and workflow pins without network access.

## Pull Requests

- Branch from `main`; never commit or push directly to `main`.
- Keep changes focused and add or update tests for behavior changes.
- Run the relevant tests and `python scripts/check_provenance.py`.
- Do not change dependency requirements or version numbers without
  maintainer agreement.

By contributing, you agree to follow the project's
[Code of Conduct](CODE_OF_CONDUCT.md).
