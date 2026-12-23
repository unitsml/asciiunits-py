#!/usr/bin/env python3
"""Check the repository provenance record against its canonical manifest.

`ci/native-source.json` is the single canonical provenance manifest for this
package.  The other records are projections or consumers of it:

* `native-source.json` is the flat projection read by the build script;
* `python/asciiunits/provenance.json` is packaged into the wheel and records
  the build receipt (the committed artifact embedded by the pinned
  asciiunits-rs revision);
* `tests/corpus-pin.json` pins the shared testsuite corpus;
* the CI workflows check out the testsuite at the canonical corpus revision
  and pin every action to a commit SHA.

Run from the repository root: ``python scripts/check_provenance.py``.
The script uses only the standard library and never touches the network.
"""
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
CANONICAL = ROOT / "ci/native-source.json"
FLAT = ROOT / "native-source.json"
PROVENANCE = ROOT / "python/asciiunits/provenance.json"
CORPUS_PIN = ROOT / "tests/corpus-pin.json"
WORKFLOWS = ROOT / ".github/workflows"


class CheckError(Exception):
    pass


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def require(condition, message):
    if not condition:
        raise CheckError(message)


def flat_projection(manifest):
    """Expected flat `native-source.json` values derived from the canonical manifest."""
    native = manifest["native"]
    deps = native["deps"]
    artifact = deps["asciiunits_artifact"]
    corpus = deps["asciiunits_testsuite"]
    model = deps["asciiunits_model"]
    return {
        "canonical_manifest": "ci/native-source.json",
        "artifact_repository": artifact["repository"],
        "artifact_source": artifact["revision"],
        "artifact_sha256": artifact["sha256"],
        "artifact_checksum": artifact["checksum"],
        "edition": artifact["edition"],
        "corpus_repository": corpus["repository"],
        "corpus_source": corpus["revision"],
        "corpus_path": corpus["path"],
        "corpus_sha256": corpus["sha256"],
        "parsanol": deps["parsanol_rs"]["version"],
        "mapper_source_sha256": model["mapper_source_sha256"],
        "model_source_sha256": model["model_source_sha256"],
        "mapper_dist_sha256": model["mapper_dist_sha256"],
        "model_oracle_sha256": model["model_oracle_sha256"],
        "native_source_commit": native["revision"],
    }


def check_flat(manifest):
    flat = load_json(FLAT)
    expected = flat_projection(manifest)
    require(flat == expected,
            "native-source.json differs from the ci/native-source.json projection")
    return expected


def check_provenance(manifest):
    provenance = load_json(PROVENANCE)
    native = manifest["native"]
    artifact = native["deps"]["asciiunits_artifact"]
    require(provenance["abi_version"] == 1, "provenance abi_version is not 1")
    require(provenance["binding"] == native["kind"],
            "provenance binding differs from the canonical manifest")
    require(provenance["native_repository"] == native["repository"],
            "provenance native_repository differs from the canonical manifest")
    require(provenance["native_source_commit"] == native["revision"],
            "provenance native_source_commit differs from the canonical manifest")
    require(provenance["parsanol"] == native["deps"]["parsanol_rs"]["version"],
            "provenance parsanol differs from the canonical manifest")
    require(provenance["artifact_repository"] == artifact["repository"],
            "provenance artifact_repository differs from the canonical manifest")
    require(provenance["artifact_source"] == artifact["revision"],
            "provenance artifact_source differs from the canonical manifest")
    require(provenance["artifact_sha256"] == artifact["sha256"],
            "provenance artifact_sha256 differs from the canonical manifest")
    require(provenance["artifact_checksum"] == artifact["checksum"],
            "provenance artifact_checksum differs from the canonical manifest")
    return provenance


def check_corpus_pin(manifest):
    pin = load_json(CORPUS_PIN)
    corpus = manifest["native"]["deps"]["asciiunits_testsuite"]
    expected = {
        "repository": corpus["repository"],
        "commit": corpus["revision"],
        "path": corpus["path"],
        "sha256": corpus["sha256"],
        "artifact_checksum": corpus["artifact_checksum"],
        "checkout": corpus["checkout"],
    }
    require(pin == expected,
            "tests/corpus-pin.json differs from the canonical manifest corpus pin")
    return pin


def check_workflows(manifest):
    corpus = manifest["native"]["deps"]["asciiunits_testsuite"]
    corpus_refs = 0
    checkout = re.compile(
        r"repository:\s*unitsml/asciiunits-testsuite\s*\n"
        r"(?:[ \t]*#.*\n)*[ \t]*ref:\s*(\S+)"
    )
    pinned = re.compile(r"^[0-9a-f]{40}$")
    for path in sorted(WORKFLOWS.glob("*.yml")) + sorted(WORKFLOWS.glob("*.yaml")):
        text = path.read_text(encoding="utf-8")
        for match in checkout.finditer(text):
            corpus_refs += 1
            require(match.group(1) == corpus["revision"],
                    f"{path.name}: testsuite checkout ref {match.group(1)} "
                    "differs from the canonical corpus revision")
        for line in text.splitlines():
            match = re.search(r"uses:\s*([^\s#]+)(?:\s+#\s*(.+))?$", line.strip())
            if not match:
                continue
            target = match.group(1)
            if target.startswith("./"):
                continue
            require("@" in target, f"{path.name}: unpinned action {target}")
            ref = target.rsplit("@", 1)[1]
            require(pinned.fullmatch(ref) is not None,
                    f"{path.name}: action {target} is not pinned to a full commit SHA")
            require(match.group(2), f"{path.name}: action {target} has no version comment")
    require(corpus_refs > 0, "no workflow checks out the pinned testsuite corpus")


def check_tests(manifest):
    for test in manifest.get("tests", []):
        require((ROOT / test).is_file(), f"canonical manifest names a missing test {test}")


def main():
    manifest = load_json(CANONICAL)
    check_flat(manifest)
    check_provenance(manifest)
    check_corpus_pin(manifest)
    check_workflows(manifest)
    check_tests(manifest)
    print("provenance manifests, corpus pin and workflow pins agree")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except CheckError as error:
        print(f"provenance check failed: {error}", file=sys.stderr)
        sys.exit(1)
