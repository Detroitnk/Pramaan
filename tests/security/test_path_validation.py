"""Security-focused tests for path validation.

Verifies that input validators reject path traversal attempts, null bytes,
and other potentially malicious inputs.
"""

from __future__ import annotations

import pytest

from app.utils import validators


class TestPathTraversal:
    def test_rejects_parent_traversal(self, tmp_path):
        # A path with ../ that resolves outside the expected scope.
        attack = str(tmp_path / ".." / ".." / "Windows" / "System32")
        # validate_folder should reject non-existent directories.
        # The traversal itself isn't dangerous since we resolve, but
        # the resulting path should not exist (or be rejected if it does).
        with pytest.raises(validators.ValidationError):
            validators.validate_folder(attack)

    def test_rejects_empty_path(self):
        with pytest.raises(validators.ValidationError):
            validators.validate_folder("")

    def test_rejects_whitespace_only(self):
        with pytest.raises(validators.ValidationError):
            validators.validate_folder("   ")


class TestNullByteInjection:
    def test_rejects_null_byte_in_path(self):
        with pytest.raises((validators.ValidationError, ValueError)):
            validators.validate_folder("/tmp/evidence\x00malicious")

    def test_rejects_null_byte_in_algorithm(self):
        with pytest.raises(validators.ValidationError):
            validators.validate_algorithms(
                ["SHA256\x00DROP"], ["SHA256", "MD5"]
            )


class TestAlgorithmValidation:
    def test_rejects_injection_via_algorithm_name(self):
        with pytest.raises(validators.ValidationError):
            validators.validate_algorithms(
                ["SHA256; rm -rf /"], ["SHA256", "MD5"]
            )

    def test_rejects_empty_string_algorithm(self):
        with pytest.raises(validators.ValidationError):
            validators.validate_algorithms([""], ["SHA256"])


class TestChunkSizeSafety:
    def test_negative_clamped_to_minimum(self):
        result = validators.clamp_chunk_size(-1)
        assert result >= 4096

    def test_zero_clamped_to_minimum(self):
        result = validators.clamp_chunk_size(0)
        assert result >= 4096

    def test_huge_clamped_to_maximum(self):
        result = validators.clamp_chunk_size(10**18)
        assert result <= 64 * 1024 * 1024

    def test_non_numeric_clamped(self):
        result = validators.clamp_chunk_size("not a number")
        assert result >= 4096


class TestNormalizerSafety:
    def test_unknown_theme_defaults_safely(self):
        assert validators.normalize_theme("<script>alert('xss')</script>") == "dark"

    def test_unknown_sort_key_defaults(self):
        assert validators.normalize_sort_key("'; DROP TABLE --") == "name"

    def test_unknown_animation_speed_defaults(self):
        assert validators.normalize_animation_speed("exploit") == "normal"


class TestLongPaths:
    def test_very_long_folder_name(self, tmp_path):
        """Paths longer than 260 chars should be handled gracefully."""
        # Try to validate a very long non-existent path.
        long_name = "A" * 300
        with pytest.raises(validators.ValidationError):
            validators.validate_folder(str(tmp_path / long_name))
