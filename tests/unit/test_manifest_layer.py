"""Unit tests for the Manifest Layer (Loader, Validator, Model)."""

import json
import pytest
from pathlib import Path

from folderhash.manifest import ManifestLoader, ManifestValidator, ManifestModel, MANIFEST_VERSION
from folderhash.exceptions import ManifestError, ValidationError, CompatibilityError

@pytest.fixture
def valid_manifest_doc():
    return {
        "manifest_version": MANIFEST_VERSION,
        "tool": "folderhash",
        "tool_version": "1.1.0",
        "generated_at": "2026-07-15T00:00:00Z",
        "root": "C:/test_root",
        "algorithms": ["SHA256"],
        "files": [
            {
                "path": "test.txt",
                "size": 1024,
                "modified": "2026-07-15T00:00:00Z",
                "hashes": {"SHA256": "abcdef"}
            }
        ]
    }


def test_validator_accepts_valid_doc(valid_manifest_doc):
    ManifestValidator.validate(valid_manifest_doc)


def test_validator_rejects_non_dict():
    with pytest.raises(ValidationError, match="Document must be a JSON object"):
        ManifestValidator.validate(["not", "a", "dict"])


def test_validator_rejects_missing_version(valid_manifest_doc):
    del valid_manifest_doc["manifest_version"]
    with pytest.raises(ValidationError, match="Missing 'manifest_version'"):
        ManifestValidator.validate(valid_manifest_doc)


def test_validator_rejects_future_version(valid_manifest_doc):
    valid_manifest_doc["manifest_version"] = 999
    with pytest.raises(CompatibilityError, match="newer than supported version"):
        ManifestValidator.validate(valid_manifest_doc)


def test_validator_rejects_missing_keys(valid_manifest_doc):
    del valid_manifest_doc["files"]
    with pytest.raises(ValidationError, match="Missing required key: 'files'"):
        ManifestValidator.validate(valid_manifest_doc)


def test_validator_rejects_invalid_files_array(valid_manifest_doc):
    valid_manifest_doc["files"] = "not_an_array"
    with pytest.raises(ValidationError, match="'files' must be a JSON array"):
        ManifestValidator.validate(valid_manifest_doc)


def test_loader_loads_valid_manifest(tmp_path, valid_manifest_doc):
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps(valid_manifest_doc), encoding="utf-8")
    
    loader = ManifestLoader()
    model = loader.load(manifest_path)
    
    assert isinstance(model, ManifestModel)
    assert model.manifest_version == MANIFEST_VERSION
    assert model.root == "C:/test_root"
    assert len(model.files) == 1
    assert model.files[0]["path"] == "test.txt"


def test_loader_raises_on_missing_file(tmp_path):
    loader = ManifestLoader()
    with pytest.raises(ManifestError, match="File not found"):
        loader.load(tmp_path / "missing.json")


def test_loader_raises_on_invalid_json(tmp_path):
    manifest_path = tmp_path / "broken.json"
    manifest_path.write_text("{ broken_json: [ }", encoding="utf-8")
    
    loader = ManifestLoader()
    with pytest.raises(ManifestError, match="Invalid JSON encoding"):
        loader.load(manifest_path)
