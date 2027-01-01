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
wheel serves every supported Python. The native parser is built once per
process and reused by every parse call.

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
revision (`bda1345c...`) embeds `artifacts/unitsml.json` from
`unitsml/asciiunits` `b0169df4c952bc2a266006b6f60916b2bd7ae08d`
(`sha256:f8492fc10cde058421497c03d755c0b429cfc2252f50f15aed8a4943d1ba1c37`,
Parsanol checksum `sha256:8797b849fdd26f9cc2ebb58cf9354049b996ea017e8d941532b8fc2a83275769`)
and checks its bytes when building. It is not a claim about the current
head of `unitsml/asciiunits`; moving the embedded artifact requires moving
the `asciiunits-rs` pin and regenerating the wheel, not rewriting this
record.
