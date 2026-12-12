"""
Tests for pipeline/translate.py (no network: the model call is replaced).
Run with: python -m pytest tests/test_translate.py -v
"""

import json
import os
from unittest import mock

import pytest

from pipeline import translate


def _segs(n):
    return [{"id": i, "start": i * 2.0, "end": i * 2.0 + 2.0, "text": f"line {i}"} for i in range(n)]


def test_parse_plain_object():
    out = translate._parse_translations('{"0": "hola", "1": "adios"}', [0, 1])
    assert out == {0: "hola", 1: "adios"}


def test_parse_wrapped_object():
    raw = json.dumps({"translations": {"0": "hola", "1": "adios"}})
    assert translate._parse_translations(raw, [0, 1]) == {0: "hola", 1: "adios"}


def test_parse_list_of_objects():
    raw = json.dumps([{"id": 0, "text": "hola"}, {"id": 1, "translation": "adios"}])
    assert translate._parse_translations(raw, [0, 1]) == {0: "hola", 1: "adios"}


def test_parse_ignores_unknown_ids_and_blank_lines():
    raw = json.dumps({"0": "hola", "1": "   ", "99": "extra"})
    assert translate._parse_translations(raw, [0, 1]) == {0: "hola"}


def test_translate_segments_fills_every_segment(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test")
    fake = lambda client, batch, name, code="": {s["id"]: f"es {s['id']}" for s in batch}
    with mock.patch.object(translate, "Groq"), mock.patch.object(translate, "_translate_batch", fake):
        out = translate.translate_segments(_segs(25), "es")
    assert [s["translated_text"] for s in out] == [f"es {i}" for i in range(25)]


def test_missing_segments_are_retried_then_fail_loudly(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test")
    # The model never returns segment 3.
    fake = lambda client, batch, name, code="": {s["id"]: "x" for s in batch if s["id"] != 3}
    with mock.patch.object(translate, "Groq"), mock.patch.object(translate, "_translate_batch", fake):
        with pytest.raises(RuntimeError) as err:
            translate.translate_segments(_segs(5), "es")
    assert "[3]" in str(err.value)


def test_unsupported_language_is_rejected(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test")
    with pytest.raises(ValueError):
        translate.translate_segments(_segs(1), "xx")
