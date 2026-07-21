"""Configuration persistence service.

Loads, validates, persists, and resets the Desktop configuration
(``config.json``). Implements the configuration lifecycle from
``.ai-docs/APPLICATION_LIFECYCLE.md``:

* Missing config -> create defaults.
* Corrupt config -> quarantine as ``.corrupt``, restore from ``.bak`` if present,
  else fall back to defaults, and warn.
* Every save is atomic (temp file + ``os.replace``) and refreshes the backup.

All values are validated/clamped on load so downstream code can trust them.
"""

from __future__ import annotations

import json
import logging
import os
import threading
from typing import Any

from app.config import DesktopConfig
from app.platform import paths
from app.utils import validators

logger = logging.getLogger(__name__)


class ConfigService:
    """Thread-safe owner of the in-memory :class:`DesktopConfig` singleton.

    Thread Safety:
        All reads and writes are guarded by an internal lock. Writes persist to
        disk atomically before returning.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._config: DesktopConfig = DesktopConfig()
        self._event_bus = None

    def _update_in_place(self, new_config: DesktopConfig) -> None:
        """Update the in-memory config in-place to preserve external references."""
        import dataclasses
        for field in dataclasses.fields(self._config):
            setattr(self._config, field.name, getattr(new_config, field.name))

    def set_event_bus(self, event_bus: Any) -> None:
        """Attach the event bus for broadcasting config updates."""
        with self._lock:
            self._event_bus = event_bus

    def _notify_update(self) -> None:
        """Broadcast the updated config to subscribers."""
        if self._event_bus is not None:
            self._event_bus.emit_async("config.updated", self._config)

    # -- Loading --------------------------------------------------------------
    def load(self) -> DesktopConfig:
        """Load configuration from disk, creating or recovering as needed.

        Returns the validated in-memory configuration.
        """
        with self._lock:
            config_path = paths.config_file()
            if not config_path.exists():
                logger.info("No config file found; creating defaults")
                self._update_in_place(DesktopConfig())
                self._write_to_disk(self._config)
                return self._config

            try:
                raw = json.loads(config_path.read_text(encoding="utf-8"))
                config = DesktopConfig.from_dict(raw)
                self._update_in_place(config)
                self._validate(self._config)
                logger.info("Configuration loaded", extra={"source": "file"})
                self._write_backup(self._config)
                return self._config
            except (json.JSONDecodeError, ValueError, OSError) as exc:
                logger.warning(
                    "Config load failed (%s); recovering", exc,
                    extra={"code": "FH-1000"},
                )
                return self._recover(config_path)

    def _recover(self, config_path: Any) -> DesktopConfig:
        """Quarantine a corrupt config and restore from backup or defaults."""
        try:
            corrupt_path = config_path.with_suffix(".json.corrupt")
            os.replace(config_path, corrupt_path)
            logger.warning("Quarantined corrupt config to %s", corrupt_path.name)
        except OSError:
            logger.warning("Could not quarantine corrupt config")

        backup_path = paths.config_backup_file()
        if backup_path.exists():
            try:
                raw = json.loads(backup_path.read_text(encoding="utf-8"))
                self._update_in_place(DesktopConfig.from_dict(raw))
                self._validate(self._config)
                logger.info("Restored configuration from backup")
                self._write_to_disk(self._config)
                return self._config
            except (json.JSONDecodeError, ValueError, OSError):
                logger.warning("Backup config also unreadable; using defaults")

        self._update_in_place(DesktopConfig())
        self._write_to_disk(self._config)
        return self._config

    # -- Validation -----------------------------------------------------------
    def _validate(self, config: DesktopConfig) -> DesktopConfig:
        """Clamp/normalize all constrained fields to safe values."""
        config.theme = validators.normalize_theme(config.theme)
        config.animation_speed = validators.normalize_animation_speed(
            config.animation_speed
        )
        config.default_sort_key = validators.normalize_sort_key(
            config.default_sort_key
        )
        config.font_size = validators.clamp_font_size(config.font_size)
        config.default_chunk_size = validators.clamp_chunk_size(
            config.default_chunk_size
        )
        if not config.default_algorithms:
            config.default_algorithms = ["SHA256"]
        config.max_recent_scans = max(1, min(500, int(config.max_recent_scans)))
        return config

    # -- Saving ---------------------------------------------------------------
    def save(self, config: DesktopConfig | None = None) -> None:
        """Persist ``config`` (or the current in-memory config) atomically."""
        with self._lock:
            if config is not None and config is not self._config:
                self._update_in_place(config)
            self._validate(self._config)
            self._write_to_disk(self._config)
            self._notify_update()

    def reset(self) -> DesktopConfig:
        """Reset configuration to factory defaults and persist."""
        with self._lock:
            self._update_in_place(DesktopConfig())
            self._write_to_disk(self._config)
            logger.info("Configuration reset to defaults")
            self._notify_update()
            return self._config

    # -- Single-value accessors ----------------------------------------------
    @property
    def config(self) -> DesktopConfig:
        """The current in-memory configuration."""
        with self._lock:
            return self._config

    def get(self, key: str) -> Any:
        """Return a single configuration value by attribute name."""
        with self._lock:
            return getattr(self._config, key)

    def set(self, key: str, value: Any) -> None:
        """Set a single configuration value and persist atomically."""
        with self._lock:
            setattr(self._config, key, value)
            self._validate(self._config)
            self._write_to_disk(self._config)
            self._notify_update()

    # -- Disk I/O -------------------------------------------------------------
    def _write_to_disk(self, config: DesktopConfig) -> None:
        """Atomically write the config, then refresh the backup."""
        config_path = paths.config_file()
        config_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = config_path.with_suffix(".json.tmp")
        payload = json.dumps(config.to_dict(), indent=2, ensure_ascii=False)
        tmp_path.write_text(payload, encoding="utf-8")
        os.replace(tmp_path, config_path)  # atomic on Windows and POSIX
        self._write_backup(config)

    @staticmethod
    def _write_backup(config: DesktopConfig) -> None:
        """Write the last-known-good backup (best effort)."""
        try:
            backup_path = paths.config_backup_file()
            backup_path.parent.mkdir(parents=True, exist_ok=True)
            backup_path.write_text(
                json.dumps(config.to_dict(), indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        except OSError as exc:
            logger.warning("Could not write config backup: %s", exc)
