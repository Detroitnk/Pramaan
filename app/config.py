"""Desktop application configuration model.

Defines :class:`DesktopConfig`, the persisted configuration dataclass, plus
serialization to/from the ``config.json`` schema documented in
``.ai-docs/DATA_MODELS.md``. Loading, validation, and disk persistence live in
:mod:`app.services.config_service`; this module only defines the shape and the
(de)serialization contract.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any

class AfterScanAction(str, Enum):
    """Behavior after a scan completes successfully."""
    SHOW_HUB = "show_hub"
    OPEN_EXPORT = "open_export"
    STAY = "stay"

#: Current config schema version, for forward-compatible evolution.
CONFIG_VERSION: int = 1

#: Valid values for constrained fields (enforced by the config service).
VALID_THEMES: tuple[str, ...] = ("dark", "light", "system")
VALID_ANIMATION_SPEEDS: tuple[str, ...] = ("none", "reduced", "normal")
VALID_SORT_KEYS: tuple[str, ...] = ("name", "path", "size", "modified")

#: Bounds for numeric fields, used during validation.
MIN_CHUNK_SIZE: int = 4096
MAX_CHUNK_SIZE: int = 64 * 1024 * 1024
MIN_FONT_SIZE: int = 9
MAX_FONT_SIZE: int = 24


@dataclass
class WindowState:
    """Persisted window position, size, and layout state."""

    width: int = 1280
    height: int = 800
    x: int | None = None  # None -> center on screen
    y: int | None = None
    maximized: bool = False
    sidebar_width: int = 250


@dataclass
class DesktopConfig:
    """Persisted application configuration for the Desktop app.

    Mirrors the ``config.json`` schema in ``.ai-docs/DATA_MODELS.md``. All
    fields have safe defaults so a missing or partial config always yields a
    usable configuration.
    """

    # Schema
    version: int = CONFIG_VERSION

    # Appearance
    theme: str = "system"
    font_size: int = 13
    animation_speed: str = "normal"
    language: str = "en"
    ui_density: str = "comfortable"

    # Scanning defaults
    default_algorithms: list[str] = field(default_factory=lambda: ["SHA256","MD5"])
    default_chunk_size: int = 1048576
    default_exclude_patterns: list[str] = field(default_factory=list)
    default_sort_key: str = "name"
    collect_stats: bool = True
    # Forensic default: hidden files are evidence and MUST be acquired and
    # hashed like any other file. Users can still exclude them explicitly by
    # unchecking the scan-hidden option or via exclude patterns. Verification
    # enumerates hidden files too (os.walk), so a manifest that includes them
    # verifies cleanly instead of reporting false NEW entries.
    scan_hidden_files: bool = True
    follow_symlinks: bool = False
    max_file_size: int = 0
    recursive_scan: bool = True

    # Behavior
    confirm_on_exit: bool = True
    minimize_to_tray: bool = False
    start_minimized: bool = False
    check_updates: bool = True
    # Version the user chose to skip in the update prompt ("" = none). Compared
    # semantically by the update service, never as a raw string.
    skipped_update_version: str = ""
    after_scan_action: AfterScanAction = AfterScanAction.SHOW_HUB

    # Export & Verify
    default_export_folder: str = ""
    export_naming_pattern: str = "scan_{date}_{time}"
    preferred_export_formats: list[str] = field(default_factory=lambda: ["csv", "json"])
    default_verify_algorithms: list[str] = field(default_factory=lambda: ["SHA256"])
    save_verification_history: bool = True
    manifest_author: str = ""
    strict_verification: bool = False
    ignore_timestamps: bool = False

    # Performance & Advanced
    log_directory: str = ""
    log_level: str = "INFO"
    max_worker_threads: int = 4
    max_cache_size_mb: int = 500
    enable_telemetry: bool = False

    # History
    max_recent_scans: int = 50

    # Window state
    window: WindowState = field(default_factory=WindowState)
    dialog_states: dict[str, WindowState] = field(default_factory=dict)

    # -- Serialization --------------------------------------------------------
    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable dict matching the config schema."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DesktopConfig":
        """Build a config from a (possibly partial) dict.

        Unknown keys are ignored and missing keys fall back to defaults, so a
        config written by a newer or older version still loads. Value
        validation is the responsibility of the config service.
        """
        defaults = cls()
        window_data = data.get("window") or {}
        window = WindowState(
            width=window_data.get("width", defaults.window.width),
            height=window_data.get("height", defaults.window.height),
            x=window_data.get("x", defaults.window.x),
            y=window_data.get("y", defaults.window.y),
            maximized=window_data.get("maximized", defaults.window.maximized),
            sidebar_width=window_data.get(
                "sidebar_width", defaults.window.sidebar_width
            ),
        )
        
        dialog_states_data = data.get("dialog_states", {})
        dialog_states = {}
        for key, val in dialog_states_data.items():
            if isinstance(val, dict):
                dialog_states[key] = WindowState(
                    width=val.get("width", defaults.window.width),
                    height=val.get("height", defaults.window.height),
                    x=val.get("x", None),
                    y=val.get("y", None),
                    maximized=val.get("maximized", False),
                )

        return cls(
            version=data.get("version", defaults.version),
            theme=data.get("theme", defaults.theme),
            font_size=data.get("font_size", defaults.font_size),
            animation_speed=data.get("animation_speed", defaults.animation_speed),
            language=data.get("language", defaults.language),
            ui_density=data.get("ui_density", defaults.ui_density),
            default_algorithms=list(
                data.get("default_algorithms", defaults.default_algorithms)
            ),
            default_chunk_size=data.get(
                "default_chunk_size", defaults.default_chunk_size
            ),
            default_exclude_patterns=list(
                data.get("default_exclude_patterns", defaults.default_exclude_patterns)
            ),
            default_sort_key=data.get("default_sort_key", defaults.default_sort_key),
            collect_stats=data.get("collect_stats", defaults.collect_stats),
            scan_hidden_files=data.get("scan_hidden_files", defaults.scan_hidden_files),
            follow_symlinks=data.get("follow_symlinks", defaults.follow_symlinks),
            max_file_size=data.get("max_file_size", defaults.max_file_size),
            recursive_scan=data.get("recursive_scan", defaults.recursive_scan),
            confirm_on_exit=data.get("confirm_on_exit", defaults.confirm_on_exit),
            minimize_to_tray=data.get("minimize_to_tray", defaults.minimize_to_tray),
            start_minimized=data.get("start_minimized", defaults.start_minimized),
            check_updates=data.get("check_updates", defaults.check_updates),
            skipped_update_version=data.get(
                "skipped_update_version", defaults.skipped_update_version
            ),
            after_scan_action=AfterScanAction(data.get("after_scan_action", defaults.after_scan_action)),
            default_export_folder=data.get(
                "default_export_folder", defaults.default_export_folder
            ),
            export_naming_pattern=data.get("export_naming_pattern", defaults.export_naming_pattern),
            preferred_export_formats=list(
                data.get("preferred_export_formats", defaults.preferred_export_formats)
            ),
            default_verify_algorithms=list(
                data.get("default_verify_algorithms", defaults.default_verify_algorithms)
            ),
            save_verification_history=data.get("save_verification_history", defaults.save_verification_history),
            manifest_author=data.get("manifest_author", defaults.manifest_author),
            strict_verification=data.get("strict_verification", defaults.strict_verification),
            ignore_timestamps=data.get("ignore_timestamps", defaults.ignore_timestamps),
            log_directory=data.get("log_directory", defaults.log_directory),
            log_level=data.get("log_level", defaults.log_level),
            max_worker_threads=data.get("max_worker_threads", defaults.max_worker_threads),
            max_cache_size_mb=data.get("max_cache_size_mb", defaults.max_cache_size_mb),
            enable_telemetry=data.get("enable_telemetry", defaults.enable_telemetry),
            max_recent_scans=data.get("max_recent_scans", defaults.max_recent_scans),
            window=window,
            dialog_states=dialog_states,
        )
