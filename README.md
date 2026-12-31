# AsciiUnits for Python

`parse_shape(text)` exposes the sealed edition-2 Parsanol captures.
`parse(text)` returns the AsciiUnits structural model as JSON-compatible
values. `try_parse(text)` returns `None` for a grammar refusal.
`parse_model(text)` returns the typed `Asciiunits::Model::Document` as its
portable JSON. The Rust core builds it with the LutaML models generated from
the Ruby model, so it holds the same captures as the Ruby gem's
`Asciiunits.parse_model`. Exact integers, such as a slice's offset, are
decimal strings. `to_portable_json(model)` writes that JSON as the Rust core
does. `ParseError` includes original UTF-8 byte offsets. `ResourceLimitError`
carries the native depth and budget. The platform wheel supplies the compiled
PyO3 extension (abi3), so installing needs no Rust toolchain and the same
wheel serves every supported Python.

Build a host wheel with [maturin](https://www.maturin.rs) already installed:

```sh
maturin build --release --locked --out dist
```

The tests replay the shared corpus from unitsml/asciiunits-testsuite at the
commit in `tests/corpus-pin.json`, and check its bytes against the pin. Set
`ASCIIUNITS_TESTSUITE` to a checkout of that commit before running them.

## Provenance and build receipt

`ci/native-source.json` is the single canonical provenance manifest:
it pins the `asciiunits-rs` revision, Parsanol version, the embedded
`unitsml/asciiunits` artifact (repository, source revision, file SHA-256,
Parsanol checksum and edition), the testsuite corpus pin and the model
hashes. `native-source.json` is a flat projection of that manifest read by
the build script; `python/asciiunits/provenance.json` is the copy packaged
into the wheel; `tests/corpus-pin.json` pins the replay corpus.
`scripts/check_provenance.py` checks that these records agree and that
workflow actions are pinned to full commit SHAs; it runs in CI.

The artifact fields are a **build receipt**: the pinned `asciiunits-rs`
revision (`c09fd8cb...`) embeds `artifacts/unitsml.json` from
`unitsml/asciiunits` `fda74f6562ff5300fcff45fbb5f45637a999b31a`
(`sha256:8fbd5a987c1221c1184ffa0b65785b55b05e29cb32445094b325b41074637565`,
Parsanol checksum `sha256:0c9e939cb83b15f44654c603e05f0faefb547d32bfd73f9151b46f8dabf80aaf`)
and checks its bytes when building. It is not a claim about the current
head of `unitsml/asciiunits`; moving the embedded artifact requires moving
the `asciiunits-rs` pin and regenerating the wheel, not rewriting this
record.
