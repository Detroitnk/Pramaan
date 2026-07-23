"""Diagnostic ZIP assembler.

Builds a ``Pramaan_Diagnostic_<date>.zip`` containing:

* ``health_report.json`` — the :class:`~app.diagnostics.health.HealthReport`
  serialized as JSON.
* ``system_info.json`` — raw system information snapshot.
* ``version_info.json`` — application and engine version constants.
* ``config_redacted.json`` — user config with file paths redacted.
* ``env_vars_filtered.json`` — safe environment variables (no tokens, secrets).
* ``last_5_logs/*.log`` — the 5 most recent log files (by mtime), redacted.
* ``crash/*.txt`` — any crash reports found in the crash directory.

All user-identifying file paths are redacted before inclusion.  The ZIP is
written to the platform temp directory and returned as a :class:`Path`.

**NEVER** includes: passwords, tokens, personal documents, private files,
full PATH, or APPDATA contents.
"""

from __future__ import annotations

import datetime
import json
import os
import zipfile
from pathlib import Path

from app.diagnostics.health import HealthChecker, HealthReport
from app.diagnostics.report import CheckResult


#: Environment variable names that are NEVER included (case-insensitive).
_SENSITIVE_ENV_VARS = frozenset({
    "path", "psmodulepath", "pathext",
    # Tokens and secrets
    "github_token", "gh_token", "api_key", "api_secret",
    "aws_access_key_id", "aws_secret_access_key", "aws_session_token",
    "azure_client_secret", "azure_tenant_id",
    "npm_token", "pypi_token", "nuget_api_key",
    "secret", "password", "passwd", "token",
    # Other sensitive
    "home", "userprofile", "homepath", "homedrive",
    "appdata", "localappdata", "temp", "tmp",
})


def _redact_user_paths(text: str) -> str:
    """Replace the user's home directory with ``<USER_HOME>``."""
    home = os.path.expanduser("~")
    # Handle both forward and back slashes
    text = text.replace(home.replace("\\", "/"), "<USER_HOME>")
    text = text.replace(home, "<USER_HOME>")
    return text


def _serialize_check_result(result: CheckResult) -> dict:
    """Serialize a :class:`CheckResult` to a JSON-safe dict."""
    d = {
        "name": result.name,
        "status": result.status,
        "detail": _redact_user_paths(result.detail),
        "elapsed_ms": result.elapsed_ms,
    }
    if result.data:
        redacted_data = {}
        for k, v in result.data.items():
            if isinstance(v, str):
                redacted_data[k] = _redact_user_paths(v)
            else:
                redacted_data[k] = v
        d["data"] = redacted_data
    return d


def _serialize_health_report(report: HealthReport) -> dict:
    """Serialize a full :class:`HealthReport` to a JSON-safe dict."""
    sections = {}
    for name, checks in report.sections.items():
        sections[name] = [_serialize_check_result(c) for c in checks]

    sys_info = {}
    for k, v in report.system_info.items():
        if isinstance(v, str):
            sys_info[k] = _redact_user_paths(v)
        else:
            sys_info[k] = v

    return {
        "overall": report.overall,
        "timestamp": report.timestamp,
        "sections": sections,
        "system_info": sys_info,
    }


def _get_recent_logs(n: int = 5) -> list[Path]:
    """Return up to *n* most recent log files sorted by mtime (descending)."""
    from app.platform import paths

    logs_dir = paths.logs_dir()
    if not logs_dir.exists():
        return []

    log_files = sorted(
        (f for f in logs_dir.iterdir() if f.is_file() and f.suffix == ".log"),
        key=lambda f: f.stat().st_mtime,
        reverse=True,
    )
    return log_files[:n]


def _get_version_info() -> dict:
    """Collect version constants into a JSON-safe dict."""
    from app import constants

    return {
        "desktop_version": constants.DESKTOP_VERSION,
        "engine_version": constants.ENGINE_VERSION,
        "app_name": constants.APP_NAME,
        "app_id": constants.APP_ID,
    }


def _get_redacted_config() -> dict | None:
    """Read config.json and redact file paths.  Returns None if unreadable."""
    from app.platform import paths

    config_path = paths.config_file()
    if not config_path.exists():
        return None
    try:
        content = config_path.read_text(encoding="utf-8")
        config = json.loads(content)
        redacted = {}
        for k, v in config.items():
            if isinstance(v, str) and (os.sep in v or "/" in v):
                redacted[k] = _redact_user_paths(v)
            else:
                redacted[k] = v
        return redacted
    except (OSError, json.JSONDecodeError):
        return None


def _get_filtered_env_vars() -> dict:
    """Return a filtered dict of environment variables, excluding sensitive ones."""
    filtered = {}
    for key, value in os.environ.items():
        if key.lower() in _SENSITIVE_ENV_VARS:
            continue
        # Also skip any key containing "secret", "password", "token", "key"
        lower_key = key.lower()
        if any(s in lower_key for s in ("secret", "password", "token", "key", "credential")):
            continue
        filtered[key] = _redact_user_paths(value)
    return filtered


def _get_crash_reports() -> list[tuple[str, str]]:
    """Return list of (filename, redacted_content) for crash reports."""
    from app.platform import paths

    crash = paths.crash_dir()
    if not crash.exists():
        return []

    reports = []
    for f in sorted(crash.iterdir()):
        if f.is_file() and f.suffix in (".txt", ".log"):
            try:
                content = f.read_text(encoding="utf-8", errors="replace")
                reports.append((f.name, _redact_user_paths(content)))
            except OSError:
                pass
    return reports


def build_diagnostic_zip(report: HealthReport | None = None) -> Path:
    """Run diagnostics (if needed) and assemble a redacted ZIP.

    Args:
        report: Pre-computed health report.  If ``None``, a fresh one is run.

    Returns:
        Path to the generated ZIP in the platform temp directory.
    """
    from app.platform import paths

    if report is None:
        report = HealthChecker().run()

    # Destination
    temp_dir = paths.temp_dir()
    temp_dir.mkdir(parents=True, exist_ok=True)
    date_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d_%H%M%S")
    zip_path = temp_dir / f"Pramaan_Diagnostic_{date_str}.zip"

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        # 1. Health report JSON
        report_json = json.dumps(
            _serialize_health_report(report), indent=2, ensure_ascii=False
        )
        zf.writestr("health_report.json", report_json)

        # 2. Raw system info JSON
        sys_info = {}
        for k, v in report.system_info.items():
            if isinstance(v, str):
                sys_info[k] = _redact_user_paths(v)
            else:
                sys_info[k] = v
        zf.writestr(
            "system_info.json",
            json.dumps(sys_info, indent=2, ensure_ascii=False),
        )

        # 3. Version info JSON
        zf.writestr(
            "version_info.json",
            json.dumps(_get_version_info(), indent=2, ensure_ascii=False),
        )

        # 4. Redacted config JSON
        config = _get_redacted_config()
        if config is not None:
            zf.writestr(
                "config_redacted.json",
                json.dumps(config, indent=2, ensure_ascii=False),
            )

        # 5. Filtered environment variables
        zf.writestr(
            "env_vars_filtered.json",
            json.dumps(_get_filtered_env_vars(), indent=2, ensure_ascii=False),
        )

        # 6. Last 5 log files (redacted)
        for log_file in _get_recent_logs(5):
            try:
                content = log_file.read_text(encoding="utf-8", errors="replace")
                redacted = _redact_user_paths(content)
                zf.writestr(f"last_5_logs/{log_file.name}", redacted)
            except OSError:
                pass

        # 7. Crash reports (redacted)
        for filename, content in _get_crash_reports():
            zf.writestr(f"crash/{filename}", content)

    return zip_path
