"""Unit tests for the configuration model and service."""

from __future__ import annotations

import json

from app.config import DesktopConfig
from app.platform import paths
from app.services.config_service import ConfigService


def test_config_roundtrip():
    cfg = DesktopConfig()
    restored = DesktopConfig.from_dict(cfg.to_dict())
    assert restored.theme == cfg.theme
    assert restored.window.sidebar_width == cfg.window.sidebar_width
    assert restored.default_algorithms == ["SHA256", "MD5"]


def test_config_from_partial_dict_uses_defaults():
    cfg = DesktopConfig.from_dict({"theme": "light"})
    assert cfg.theme == "light"
    assert cfg.default_chunk_size == 1048576  # default preserved
    assert cfg.window.width == 1280


def test_config_service_creates_defaults(temp_appdata):
    service = ConfigService()
    cfg = service.load()
    assert cfg.theme == "system"
    assert paths.config_file().exists()


def test_config_service_persists(temp_appdata):
    service = ConfigService()
    service.load()
    service.set("theme", "light")
    reloaded = ConfigService().load()
    assert reloaded.theme == "light"


def test_config_service_recovers_from_corruption(temp_appdata):
    service = ConfigService()
    service.load()
    paths.config_file().write_text("{not valid json", encoding="utf-8")
    recovered = ConfigService().load()
    assert recovered.theme in ("dark", "light", "system")
    assert paths.config_file().with_suffix(".json.corrupt").exists()


def test_config_service_clamps_invalid_values(temp_appdata):
    service = ConfigService()
    service.load()
    service.set("default_chunk_size", 0)
    assert service.get("default_chunk_size") >= 4096


def test_config_service_reset(temp_appdata):
    service = ConfigService()
    service.load()
    service.set("theme", "light")
    cfg = service.reset()
    assert cfg.theme == "system"
