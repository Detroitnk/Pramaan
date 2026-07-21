"""Unit tests for input validators."""

from __future__ import annotations

import pytest

from app.utils import validators


def test_validate_folder_accepts_existing_dir(tmp_path):
    result = validators.validate_folder(str(tmp_path))
    assert result == tmp_path.resolve()


def test_validate_folder_rejects_empty():
    with pytest.raises(validators.ValidationError):
        validators.validate_folder("")


def test_validate_folder_rejects_missing(tmp_path):
    with pytest.raises(validators.ValidationError):
        validators.validate_folder(str(tmp_path / "nope"))


def test_validate_folder_rejects_file(tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("x")
    with pytest.raises(validators.ValidationError):
        validators.validate_folder(str(f))


def test_validate_algorithms_ok():
    assert validators.validate_algorithms(["SHA256"], ["SHA256", "MD5"]) == ["SHA256"]


def test_validate_algorithms_rejects_empty():
    with pytest.raises(validators.ValidationError):
        validators.validate_algorithms([], ["SHA256"])


def test_validate_algorithms_rejects_unknown():
    with pytest.raises(validators.ValidationError):
        validators.validate_algorithms(["NOPE"], ["SHA256"])


def test_clamp_chunk_size():
    assert validators.clamp_chunk_size(0) == 4096
    assert validators.clamp_chunk_size(10**12) <= 64 * 1024 * 1024
    assert validators.clamp_chunk_size("bad") == 4096


def test_normalizers_default_safely():
    assert validators.normalize_theme("neon") == "dark"
    assert validators.normalize_sort_key("weird") == "name"
    assert validators.normalize_animation_speed("hyper") == "normal"
