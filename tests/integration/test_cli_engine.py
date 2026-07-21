"""Integration tests for CLI engine integration.

Verifies that the Desktop application can correctly use the bundled CLI engine
for algorithm discovery, scanning, hashing, and error handling.
"""

from __future__ import annotations

import hashlib

from folderhash.algorithms import build_default_registry
from folderhash.config import APP_VERSION, DEFAULT_CHUNK_SIZE
from folderhash.exceptions import AlgorithmNotFoundError, InvalidTargetError
from folderhash.hasher import HashEngine
from folderhash.models import FileRecord, FileStatus, ScanSummary
from folderhash.scanner import FolderScanner
from folderhash.sorting import sort_results
from folderhash.utils import format_duration, format_size


class TestAlgorithmDiscovery:
    def test_registry_has_algorithms(self):
        registry = build_default_registry()
        algorithms = registry.all()
        assert len(algorithms) >= 10

    def test_sha256_available(self):
        registry = build_default_registry()
        algo = registry.get("SHA256")
        assert algo.name == "SHA256"

    def test_md5_available(self):
        registry = build_default_registry()
        algo = registry.get("MD5")
        assert algo.name == "MD5"

    def test_unknown_algorithm_raises(self):
        import pytest

        registry = build_default_registry()
        with pytest.raises(AlgorithmNotFoundError):
            registry.get("NOPE")

    def test_all_algorithm_names(self):
        registry = build_default_registry()
        names = [a.name for a in registry.all()]
        for expected in ("SHA256", "SHA512", "MD5", "SHA1", "CRC32"):
            assert expected in names


class TestScanExecution:
    def test_scanner_enumerates_files(self, sample_tree):
        scanner = FolderScanner(sample_tree)
        records = list(scanner.scan())
        assert len(records) == 3

    def test_scanner_respects_exclude(self, sample_tree):
        scanner = FolderScanner(sample_tree, exclude_patterns=["*.log"])
        records = list(scanner.scan())
        # notes.log should be excluded
        names = [r.relative_path.name for r in records]
        assert "notes.log" not in names

    def test_scanner_invalid_folder(self, tmp_path):
        missing = tmp_path / "does_not_exist"
        import pytest

        with pytest.raises(InvalidTargetError):
            scanner = FolderScanner(missing)
            list(scanner.scan())


class TestHashGeneration:
    def test_hash_engine_produces_digests(self, sample_tree):
        registry = build_default_registry()
        algorithms = [registry.get("SHA256")]
        engine = HashEngine(algorithms, chunk_size=DEFAULT_CHUNK_SIZE)
        scanner = FolderScanner(sample_tree)
        records = list(scanner.scan())

        for record in records:
            result = engine.hash_file(record)
            assert result.status is FileStatus.HASHED
            assert "SHA256" in result.digests
            # Verify against hashlib.
            expected = hashlib.sha256(record.path.read_bytes()).hexdigest()
            assert result.digests["SHA256"] == expected

    def test_multi_algorithm_hashing(self, sample_tree):
        registry = build_default_registry()
        algorithms = [registry.get("SHA256"), registry.get("MD5")]
        engine = HashEngine(algorithms, chunk_size=DEFAULT_CHUNK_SIZE)
        scanner = FolderScanner(sample_tree)
        records = list(scanner.scan())

        for record in records:
            result = engine.hash_file(record)
            assert "SHA256" in result.digests
            assert "MD5" in result.digests


class TestResultSorting:
    def test_sort_by_name(self, sample_tree):
        registry = build_default_registry()
        algorithms = [registry.get("SHA256")]
        engine = HashEngine(algorithms)
        scanner = FolderScanner(sample_tree)
        records = list(scanner.scan())
        results = [engine.hash_file(r) for r in records]
        sorted_results = sort_results(results, "name")
        names = [r.record.relative_path.name for r in sorted_results]
        assert names == sorted(names)


class TestEngineFormatters:
    def test_format_size(self):
        assert isinstance(format_size(0), str)
        assert isinstance(format_size(1024), str)
        assert isinstance(format_size(1048576), str)

    def test_format_duration(self):
        assert isinstance(format_duration(0), str)
        assert isinstance(format_duration(65.5), str)


class TestEngineVersion:
    def test_version_is_string(self):
        assert isinstance(APP_VERSION, str)
        assert APP_VERSION  # not empty
