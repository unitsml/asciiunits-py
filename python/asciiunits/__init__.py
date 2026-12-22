"""AsciiUnits capture trees and structural models through the PyO3 extension."""

import json

from asciiunits_py import (
    AsciiUnitsNativeError,
    abi_version,
    parse_json as _parse_json,
    parse_model_json as _parse_model_json,
    parse_shape_json as _parse_shape_json,
)

__all__ = [
    "AsciiUnitsError", "ParseError", "ResourceLimitError", "NativeRuntimeError",
    "parse", "parse_shape", "try_parse", "parse_model", "to_portable_json",
]


class AsciiUnitsError(Exception):
    """Base exception with the native structured error payload."""

    def __init__(self, error):
        self.error = error
        self.category = error["category"]
        super().__init__(error.get("message", self.category))


class ParseError(AsciiUnitsError):
    """Grammar refusal. Offsets are UTF-8 bytes in the original input."""

    @property
    def byte_offset(self):
        return self.error["byte_offset"]


class ResourceLimitError(AsciiUnitsError):
    """The engine reached a parser budget."""

    @property
    def depth(self):
        return self.error["depth"]

    @property
    def max_depth(self):
        return self.error["max_depth"]


class NativeRuntimeError(AsciiUnitsError):
    """The native runtime could not load or complete the request."""


def _runtime_error(message):
    return NativeRuntimeError({"category": "runtime", "message": message})


def _call(text, native):
    if not isinstance(text, str):
        raise TypeError("AsciiUnits input must be str")
    try:
        payload = native(text)
    except AsciiUnitsNativeError as failure:
        raw = failure.args[0] if failure.args else ""
        try:
            error = json.loads(raw)
        except (TypeError, ValueError):
            raise _runtime_error("Native runtime returned an invalid error envelope") from None
        if not isinstance(error, dict) or not isinstance(error.get("category"), str):
            raise _runtime_error("Native runtime returned an invalid error envelope")
        category = error["category"]
        if category == "syntax":
            raise ParseError(error) from None
        if category in ("recursion_limit", "call_depth_limit"):
            raise ResourceLimitError(error) from None
        raise NativeRuntimeError(error) from None
    try:
        return json.loads(payload)
    except (TypeError, ValueError):
        raise _runtime_error("Native runtime returned invalid JSON") from None


def parse_shape(text):
    """Return the complete edition-2 capture tree, including slice metadata."""
    return _call(text, _parse_shape_json)


def parse(text):
    """Return the producer's structural model as JSON-compatible values."""
    return _call(text, _parse_json)


def try_parse(text):
    """Return None for a syntax refusal."""
    try:
        return parse(text)
    except ParseError:
        return None


def parse_model(text):
    """Return the typed Asciiunits::Model::Document as its portable JSON.

    The Rust core reads the capture tree through the LutaML models generated
    from the Ruby model. Exact integers, such as a slice's offset, are decimal
    strings. A grammar refusal raises ParseError.
    """
    return _call(text, _parse_model_json)


def to_portable_json(model):
    """Serialize a parse_model result the way the Rust core writes it."""
    return json.dumps(model, ensure_ascii=False, separators=(",", ":"))
