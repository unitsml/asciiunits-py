from hashlib import sha256
from importlib.resources import files
import json
import os
from pathlib import Path
import unittest

import asciiunits
import asciiunits._native as native


def pinned_corpus():
    """The shared corpus from unitsml/asciiunits-testsuite at the pinned commit.

    CI checks the testsuite out and sets ASCIIUNITS_TESTSUITE to it. The bytes
    must match tests/corpus-pin.json.
    """
    pin = json.loads(Path(__file__).with_name("corpus-pin.json").read_bytes())
    root = os.environ.get("ASCIIUNITS_TESTSUITE")
    if not root:
        raise RuntimeError(f"set ASCIIUNITS_TESTSUITE to a {pin['repository']} checkout at {pin['commit']}")
    data = (Path(root) / pin["path"]).read_bytes()
    if sha256(data).hexdigest() != pin["sha256"]:
        raise RuntimeError(f"{pin['path']} in {root} does not match the pinned sha256")
    corpus = json.loads(data)
    if corpus["artifact_checksum"] != pin["artifact_checksum"]:
        raise RuntimeError("corpus artifact checksum does not match the pin")
    return corpus


def portable(value):
    """The tree as the portable typed-model JSON writes it: exact integers
    (a slice's offset, length, line and column) are decimal strings."""
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return str(value)
    if isinstance(value, list):
        return [portable(item) for item in value]
    if isinstance(value, dict):
        return {key: portable(item) for key, item in value.items()}
    return value


class InstalledRuntimeTests(unittest.TestCase):
    def test_corpus_raw_models_and_syntax(self):
        corpus = pinned_corpus()
        models = iter(json.loads(Path(__file__).with_name("models.json").read_bytes()))
        self.assertEqual(len(corpus["cases"]), 143)
        count = 0
        for row in corpus["cases"]:
            text = row["input"]
            with self.subTest(text=text):
                if row["kind"] == "accept":
                    model = next(models)
                    self.assertEqual(model["input"], text)
                    self.assertEqual(asciiunits.parse_shape(text), row["parsanol_tree"])
                    self.assertEqual(asciiunits.parse(text), model["model"])
                    count += 1
                else:
                    self.assertEqual(row["kind"], "reject")
                    with self.assertRaises(asciiunits.ParseError):
                        asciiunits.parse_shape(text)
        self.assertEqual(count, 92)
        self.assertEqual(list(models), [])

    def test_typed_models_replay_the_corpus(self):
        corpus = pinned_corpus()
        accepted = rejected = 0
        for row in corpus["cases"]:
            text = row["input"]
            with self.subTest(text=text):
                if row["kind"] == "accept":
                    expected = {"expression": portable(row["parsanol_tree"])}
                    model = asciiunits.parse_model(text)
                    self.assertEqual(model, expected)
                    self.assertEqual(json.loads(asciiunits.to_portable_json(model)), expected)
                    accepted += 1
                else:
                    with self.assertRaises(asciiunits.ParseError):
                        asciiunits.parse_model(text)
                    rejected += 1
        self.assertEqual((accepted, rejected), (92, 51))

    def test_typed_model_json_text_and_budget(self):
        model = asciiunits.parse_model("m")
        self.assertEqual(model, {"expression": {"unit": {
            "value": "m", "offset": "0", "length": "1", "line": "1", "column": "1"}}})
        self.assertEqual(
            asciiunits.to_portable_json(model),
            '{"expression":{"unit":{"value":"m","offset":"0","length":"1","line":"1","column":"1"}}}',
        )
        with self.assertRaises(asciiunits.ResourceLimitError):
            asciiunits.parse_model("m/" * 256 + "m")
        with self.assertRaises(TypeError):
            asciiunits.parse_model(b"m")

    def test_typed_refusal_budget_and_reuse(self):
        with self.assertRaises(asciiunits.ParseError) as refusal:
            asciiunits.parse("")
        self.assertEqual(refusal.exception.byte_offset, 0)
        self.assertIsNone(asciiunits.try_parse(""))
        for call in (asciiunits.parse, asciiunits.parse_shape, asciiunits.try_parse):
            with self.assertRaises(asciiunits.ResourceLimitError) as resource:
                call("m/" * 256 + "m")
            self.assertEqual(resource.exception.category, "recursion_limit")
            self.assertGreaterEqual(resource.exception.depth, resource.exception.max_depth)
        self.assertEqual(asciiunits.parse("m"), {"unitName": "m"})

    def test_native_extension_contract(self):
        self.assertEqual(native.abi_version(), 1)
        for call in (asciiunits.parse, asciiunits.parse_shape, asciiunits.parse_model):
            with self.assertRaises(TypeError):
                call(b"m")
        self.assertEqual(asciiunits.parse("m"), {"unitName": "m"})

    def test_artifact_decibel_tokens(self):
        # The pinned artifact carries the unitsdb v2.2.9 decibel units.
        for token in ("dBW", "dBV", "dBuV",
                      "decibel_watt", "decibel_volt", "decibel_microvolt"):
            with self.subTest(token=token):
                self.assertEqual(asciiunits.parse(token), {"unitName": token})
        with self.assertRaises(asciiunits.ParseError):
            asciiunits.parse("dBmW")

    def test_artifact_sp811_tokens(self):
        for token in ("faraday", "ksi", "rpm", "cubic_mile", "foot_poundal",
                      "kip_per_square_inch", "ohm_centimeter",
                      "ohm_circular_mil_per_foot", "perm_inch_0c",
                      "us_survey_square_mile"):
            with self.subTest(token=token):
                self.assertEqual(asciiunits.parse(token), {"unitName": token})
        with self.assertRaises(asciiunits.ParseError):
            asciiunits.parse("not_a_unit")

    def test_artifact_restored_time_angle_compat_tokens(self):
        for token in ("prime_min", "'_min", "dprime_s", "\"_s"):
            with self.subTest(token=token):
                self.assertEqual(asciiunits.parse(token), {"unitName": token})

    def test_artifact_iec_62720_tokens(self):
        # The pinned artifact carries the unitsdb v2.2.12 named IEC 62720 units.
        for token in ("mho", "clo", "dpt", "Ly", "octet", "quad", "cord",
                      "us_liquid_barrel", "perm_0c", "metre_water"):
            with self.subTest(token=token):
                self.assertEqual(asciiunits.parse(token), {"unitName": token})
        with self.assertRaises(asciiunits.ParseError):
            asciiunits.parse("perm_9c")

    def test_provenance_pin(self):
        provenance = json.loads(files("asciiunits").joinpath("provenance.json").read_bytes())
        self.assertEqual(provenance["native_source_commit"], "5aa3325b5738596e5f8073fbe4dab8165dd3e738")
        self.assertEqual(provenance["parsanol"], "1.5.9")
        self.assertEqual(provenance["artifact_repository"], "unitsml/asciiunits")
        self.assertEqual(provenance["artifact_source"], "64712d1db8ec4fc4b902c18ffff0f4240513fc5e")
        self.assertEqual(provenance["artifact_sha256"],
                         "f2aa6d198bb6a138b7c7ec62edae2e8eb60c382b0d4b920468227c9b71d9c730")
        self.assertEqual(provenance["artifact_checksum"],
                         "sha256:9336bbe8b3477c4793bd0e4114c41e9c273f751812649e56dd99cbbaa3a44c30")

    def test_provenance_matches_corpus_pin(self):
        provenance = json.loads(files("asciiunits").joinpath("provenance.json").read_bytes())
        pin = json.loads(Path(__file__).with_name("corpus-pin.json").read_bytes())
        self.assertEqual(provenance["artifact_checksum"], pin["artifact_checksum"])
        # The pinned artifact is the build receipt of the pinned asciiunits-rs
        # revision; the corpus was compiled against that same artifact.
        self.assertEqual(provenance["artifact_source"], "64712d1db8ec4fc4b902c18ffff0f4240513fc5e")
        self.assertEqual(pin["sha256"],
                         "f79ab3dd34b178eeb463608ed9ef39774e49688679d22d406a26478f77deb358")

if __name__ == "__main__":
    unittest.main()
