"""Central diagnostics module for Pramaan.

Provides read-only, near-zero overhead instrumentation to collect forensic-level
evidence (timing, memory, GC, OS handles) during application execution.
"""

from __future__ import annotations

import gc
import json
import logging
import os
import platform
import sys
import threading
import time
import traceback
import uuid
import zipfile
from collections.abc import Callable
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
from typing import Any, TypeVar

import psutil

# Get application paths safely
try:
    from app.platform.windows import get_appdata_dir
except ImportError:
    def get_appdata_dir() -> Path:
        return Path(os.getenv("APPDATA", ".")) / "Pramaan"

try:
    from app.diagnostics.logging import configure_diagnostic_logging
except ImportError:
    def configure_diagnostic_logging(log_dir: Path) -> None:
        pass

SCHEMA_VERSION = 1
_ENABLED = False
_ACTIVATION_REASON = ""
_TIMELINE: list[dict[str, Any]] = []
_LOCAL_STATE = threading.local()

logger = logging.getLogger("pramaan.diagnostics")

def is_enabled() -> bool:
    return _ENABLED

def _get_diagnostics_dir() -> Path:
    return get_appdata_dir() / "diagnostics"

def init_diagnostics(args: list[str] | None = None) -> None:
    """Initialize diagnostics based on CLI flags, env vars, or config files."""
    global _ENABLED, _ACTIVATION_REASON, _gc_start_time
    
    _TIMELINE.clear()
    _gc_start_time = 0.0

    if _ENABLED:
        return

    # Check command line
    args = args or sys.argv
    if "--diagnostic" in args:
        _ENABLED = True
        _ACTIVATION_REASON = "--diagnostic flag"
    # Check environment variable
    elif os.environ.get("PRAMAAN_DIAGNOSTICS") == "1":
        _ENABLED = True
        _ACTIVATION_REASON = "PRAMAAN_DIAGNOSTICS=1 environment variable"
    # Check file in appdata
    else:
        flag_file = get_appdata_dir() / "diagnostics.json"
        if flag_file.exists():
            _ENABLED = True
            _ACTIVATION_REASON = f"flag file at {flag_file}"

    if not _ENABLED:
        return

    diag_dir = _get_diagnostics_dir()
    configure_diagnostic_logging(diag_dir)
    
    # Register GC callback
    if hasattr(gc, "callbacks"):
        gc.callbacks.append(_gc_callback)

def set_session_id(session_id: str | None = None) -> str:
    """Set the session ID for the current thread."""
    if session_id is None:
        session_id = uuid.uuid4().hex[:8].upper()
    _LOCAL_STATE.session_id = session_id
    return session_id

def get_session_id() -> str | None:
    """Get the session ID for the current thread."""
    return getattr(_LOCAL_STATE, "session_id", None)

def set_state(state: str) -> None:
    _LOCAL_STATE.state = state

def get_state() -> str | None:
    return getattr(_LOCAL_STATE, "state", None)

def _get_system_metrics(measure_cpu: bool = False) -> dict[str, Any]:
    process = psutil.Process()
    mem_info = process.memory_info()
    sys_mem = psutil.virtual_memory()
    
    metrics = {
        "memory_process_mb": round(mem_info.rss / (1024 * 1024), 2),
        "memory_system_free_mb": round(sys_mem.available / (1024 * 1024), 2),
        "open_handles": process.num_handles() if hasattr(process, "num_handles") else None,
        "cpu_percent": None,
    }
    
    # Page file usage (Virtual memory committed)
    if hasattr(mem_info, "pagefile"):
        metrics["page_file_mb"] = round(mem_info.pagefile / (1024 * 1024), 2)
    elif hasattr(sys_mem, "used"): # fallback
        swap = psutil.swap_memory()
        metrics["page_file_mb"] = round(swap.used / (1024 * 1024), 2)
        
    if measure_cpu:
        metrics["cpu_percent"] = process.cpu_percent(interval=0.0)
        
    return metrics

def log_system_info(version: str, build_id: str = "unknown") -> None:
    """Log a one-time configuration block."""
    if not _ENABLED:
        return
        
    system_info = {
        "schema_version": SCHEMA_VERSION,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event_category": "SYSTEM",
        "event": "system_info",
        "os": f"{platform.system()} {platform.release()}",
        "python_version": platform.python_version(),
        "app_version": version,
        "build_id": build_id,
        "cpu": platform.processor(),
        "ram_gb": round(psutil.virtual_memory().total / (1024 ** 3), 1),
        "diagnostic_config": {
            "diagnostic_mode": True,
            "enabled_by": _ACTIVATION_REASON,
            "timeline_enabled": True,
            "gc_tracking": True
        }
    }
    logger.info("", extra=system_info)

_gc_start_time = 0.0

def _gc_callback(phase, info):
    """Monitor GC pauses."""
    global _gc_start_time
    if phase == "start":
        _gc_start_time = time.perf_counter()
    elif phase == "stop":
        duration_ms = (time.perf_counter() - _gc_start_time) * 1000
        if duration_ms > 10:  # Only log significant GC pauses > 10ms
            log_event("MEMORY", "gc_pause", duration_ms=round(duration_ms, 2))

def log_event(category: str, event_name: str, sub_stage: str | None = None, 
              time_ms: float | None = None, measure_cpu: bool = False, 
              exception: Exception | None = None, **kwargs) -> None:
    if not _ENABLED:
        return
        
    metrics = _get_system_metrics(measure_cpu=measure_cpu)
    
    log_entry = {
        "schema_version": SCHEMA_VERSION,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "session_id": get_session_id(),
        "event_category": category,
        "event": event_name,
        "state": get_state(),
        "thread_name": threading.current_thread().name,
        **metrics
    }
    
    if sub_stage:
        log_entry["sub_stage"] = sub_stage
    if time_ms is not None:
        log_entry["time_ms"] = round(time_ms, 2)
        
    if exception:
        log_entry["exception_trace"] = {
            "type": type(exception).__name__,
            "message": str(exception),
            "traceback": "".join(traceback.format_tb(exception.__traceback__))
        }
    else:
        log_entry["exception_trace"] = None
        
    log_entry.update(kwargs)
    logger.info("", extra=log_entry)
    
    # Append to timeline
    timeline_entry = {
        "schema_version": SCHEMA_VERSION,
        "event": f"{event_name}: {sub_stage}" if sub_stage else event_name,
        "t": time.time(), # will be made relative on dump
        "session_id": log_entry["session_id"]
    }
    _TIMELINE.append(timeline_entry)

class DiagnosticTracker:
    def __init__(self, category: str, event_name: str, sub_stage: str | None = None, 
                 measure_cpu: bool = False, **kwargs):
        self.category = category
        self.event_name = event_name
        self.sub_stage = sub_stage
        self.measure_cpu = measure_cpu
        self.kwargs = kwargs
        self.start_time = 0.0

    def __enter__(self):
        if _ENABLED:
            self.start_time = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if not _ENABLED:
            return False
            
        duration = (time.perf_counter() - self.start_time) * 1000
        log_event(
            self.category, 
            self.event_name, 
            sub_stage=self.sub_stage, 
            time_ms=duration, 
            measure_cpu=self.measure_cpu,
            exception=exc_val,
            **self.kwargs
        )
        return False

T = TypeVar('T', bound=Callable[..., Any])

def instrument_diagnostic(category: str, event_name: str, sub_stage: str | None = None, measure_cpu: bool = False, **kwargs) -> Callable[[T], T]:
    def decorator(func: T) -> T:
        @wraps(func)
        def wrapper(*args, **kw):
            if not _ENABLED:
                return func(*args, **kw)
            with DiagnosticTracker(category, event_name, sub_stage, measure_cpu, **kwargs):
                return func(*args, **kw)
        return wrapper # type: ignore
    return decorator

from collections import defaultdict
import threading

class QtEventTracker:
    _counts = defaultdict(int)
    _active = defaultdict(int)
    _lock = threading.Lock()

    def __init__(self, event_name: str):
        self.event_name = event_name
        self.start_time = 0.0

    def __enter__(self):
        if not _ENABLED: return self
        with self._lock:
            self._counts[self.event_name] += 1
            self._active[self.event_name] += 1
            current_count = self._counts[self.event_name]
            current_active = self._active[self.event_name]
            
        log_event("QT_EVENT", f"{self.event_name}_ENTER", 
                  count=current_count, recursion_depth=current_active)
        self.start_time = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if not _ENABLED: return False
        duration = (time.perf_counter() - self.start_time) * 1000
        with self._lock:
            self._active[self.event_name] -= 1
            current_count = self._counts[self.event_name]
            current_active = self._active[self.event_name]
            
        log_event("QT_EVENT", f"{self.event_name}_EXIT", 
                  time_ms=duration, count=current_count, recursion_depth=current_active)
        return False

class CheckpointTracker:
    def __init__(self, name: str):
        self.name = name
        self.start_time = 0.0

    def __enter__(self):
        if not _ENABLED:
            return self
        log_event("UI_FREEZE", f"{self.name}_START")
        self.start_time = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if not _ENABLED:
            return False
        duration = (time.perf_counter() - self.start_time) * 1000
        log_event("UI_FREEZE", f"{self.name}_END", time_ms=duration, exception=exc_val)
        return False

def generate_diagnostic_package() -> None:
    if not _ENABLED:
        return
        
    diag_dir = _get_diagnostics_dir()
    timeline_path = diag_dir / "timeline.json"
    
    # make timeline relative to first event
    if _TIMELINE:
        first_t = _TIMELINE[0]["t"]
        for entry in _TIMELINE:
            entry["t"] = round((entry["t"] - first_t) * 1000, 2)
            
    with open(timeline_path, "w", encoding="utf-8") as f:
        json.dump(_TIMELINE, f, indent=2)
        
    # ZIP package
    timestamp_str = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    zip_path = diag_dir / f"Pramaan_Diagnostics_{timestamp_str}.zip"
    
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(timeline_path, "timeline.json")
        log_path = diag_dir / "diagnostics.log"
        if log_path.exists():
            # Flush logger if possible to ensure we get latest
            for handler in logger.handlers:
                handler.flush()
            zf.write(log_path, "diagnostics.log")
            
    # Cleanup old packages
    packages = sorted(diag_dir.glob("Pramaan_Diagnostics_*.zip"), key=os.path.getmtime)
    while len(packages) > 10:
        oldest = packages.pop(0)
        try:
            oldest.unlink()
        except OSError:
            pass
