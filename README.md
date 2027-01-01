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
`unitsml/asciiunits` `64712d1db8ec4fc4b902c18ffff0f4240513fc5e`
(`sha256:f2aa6d198bb6a138b7c7ec62edae2e8eb60c382b0d4b920468227c9b71d9c730`,
Parsanol checksum `sha256:9336bbe8b3477c4793bd0e4114c41e9c273f751812649e56dd99cbbaa3a44c30`)
and checks its bytes when building. It is not a claim about the current
head of `unitsml/asciiunits`; moving the embedded artifact requires moving
the `asciiunits-rs` pin and regenerating the wheel, not rewriting this
record.
