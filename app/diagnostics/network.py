"""Network diagnostics probe.

Sub-classifiable network checks: DNS, TCP, TLS, certificate validation,
GitHub API reachability, and proxy detection.  Uses only the Python standard
library (``socket``, ``ssl``, ``urllib``).

:func:`classify_url_reason` maps low-level exceptions to human-readable
error kinds and is reused by Phase 4 (update-checker error sub-classification).

Every socket/TLS call uses an explicit ``timeout`` (<=5 s).  Never relies on
the system default.
"""

from __future__ import annotations

import logging
import socket
import ssl
import time
import urllib.request
from typing import Any

from app.diagnostics.report import CheckResult

logger = logging.getLogger("pramaan.diagnostics")

#: Default host for network probes.
_DEFAULT_HOST: str = "api.github.com"
_DEFAULT_PORT: int = 443
_DEFAULT_TIMEOUT: float = 5.0


# ---------------------------------------------------------------------------
# Error classification
# ---------------------------------------------------------------------------

def classify_url_reason(reason: BaseException | None) -> str:
    """Classify a low-level network exception into a sub-kind string.

    Returns one of:
        ``"dns_failure"``, ``"cert_failure"``, ``"tls_failure"``,
        ``"timeout"``, ``"connection_refused"``, ``"offline"``

    This function is reused by the update-service error classifier (Phase 4).
    """
    if reason is None:
        return "offline"

    # Unwrap urllib wrappers — URLError stores the original in .reason
    underlying = getattr(reason, "reason", reason)
    if underlying is not reason and isinstance(underlying, BaseException):
        reason = underlying

    if isinstance(reason, socket.gaierror):
        return "dns_failure"
    if isinstance(reason, ssl.SSLCertVerificationError):
        return "cert_failure"
    if isinstance(reason, ssl.SSLError):
        return "tls_failure"
    if isinstance(reason, (socket.timeout, TimeoutError)):
        return "timeout"
    if isinstance(reason, ConnectionRefusedError):
        return "connection_refused"
    return "offline"


# ---------------------------------------------------------------------------
# Individual probes
# ---------------------------------------------------------------------------

def check_dns(host: str = _DEFAULT_HOST) -> CheckResult:
    """Resolve *host* via DNS and report the result."""
    t0 = time.perf_counter()
    try:
        addrs = socket.getaddrinfo(host, None, socket.AF_UNSPEC, socket.SOCK_STREAM)
        ips = sorted({addr[4][0] for addr in addrs})
        elapsed = (time.perf_counter() - t0) * 1000
        return CheckResult(
            name="dns_resolution",
            status="pass",
            detail=f"{host} -> {', '.join(ips[:3])}",
            elapsed_ms=elapsed,
            data={"host": host, "addresses": ips},
        )
    except socket.gaierror as exc:
        elapsed = (time.perf_counter() - t0) * 1000
        return CheckResult(
            name="dns_resolution",
            status="fail",
            detail=f"DNS resolution failed for {host}: {exc}",
            elapsed_ms=elapsed,
            data={"host": host, "error": str(exc), "kind": "dns_failure"},
        )
    except Exception as exc:  # noqa: BLE001
        elapsed = (time.perf_counter() - t0) * 1000
        return CheckResult(
            name="dns_resolution",
            status="fail",
            detail=f"DNS check error: {exc}",
            elapsed_ms=elapsed,
            data={"host": host, "error": str(exc)},
        )


def check_tcp(
    host: str = _DEFAULT_HOST,
    port: int = _DEFAULT_PORT,
    timeout: float = _DEFAULT_TIMEOUT,
) -> CheckResult:
    """Attempt a raw TCP connection to *host*:*port*."""
    t0 = time.perf_counter()
    try:
        sock = socket.create_connection((host, port), timeout=timeout)
        sock.close()
        elapsed = (time.perf_counter() - t0) * 1000
        return CheckResult(
            name="tcp_connection",
            status="pass",
            detail=f"TCP {host}:{port} connected in {elapsed:.0f}ms",
            elapsed_ms=elapsed,
            data={"host": host, "port": port},
        )
    except (socket.timeout, TimeoutError) as exc:
        elapsed = (time.perf_counter() - t0) * 1000
        return CheckResult(
            name="tcp_connection",
            status="fail",
            detail=f"TCP {host}:{port} timed out after {timeout}s",
            elapsed_ms=elapsed,
            data={"host": host, "port": port, "error": str(exc), "kind": "timeout"},
        )
    except ConnectionRefusedError as exc:
        elapsed = (time.perf_counter() - t0) * 1000
        return CheckResult(
            name="tcp_connection",
            status="fail",
            detail=f"TCP {host}:{port} connection refused",
            elapsed_ms=elapsed,
            data={"host": host, "port": port, "error": str(exc), "kind": "connection_refused"},
        )
    except Exception as exc:  # noqa: BLE001
        elapsed = (time.perf_counter() - t0) * 1000
        kind = classify_url_reason(exc)
        return CheckResult(
            name="tcp_connection",
            status="fail",
            detail=f"TCP {host}:{port} failed: {exc}",
            elapsed_ms=elapsed,
            data={"host": host, "port": port, "error": str(exc), "kind": kind},
        )


def check_tls(
    host: str = _DEFAULT_HOST,
    port: int = _DEFAULT_PORT,
    timeout: float = _DEFAULT_TIMEOUT,
) -> CheckResult:
    """Perform a TLS handshake with *host*:*port* (no cert verification)."""
    t0 = time.perf_counter()
    try:
        # Use a permissive context to test TLS capability separately from cert
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

        raw = socket.create_connection((host, port), timeout=timeout)
        try:
            wrapped = ctx.wrap_socket(raw, server_hostname=host)
            protocol = wrapped.version() or "unknown"
            wrapped.close()
        except Exception:
            raw.close()
            raise

        elapsed = (time.perf_counter() - t0) * 1000
        return CheckResult(
            name="tls_handshake",
            status="pass",
            detail=f"TLS {host}:{port} OK (protocol: {protocol})",
            elapsed_ms=elapsed,
            data={"host": host, "port": port, "protocol": protocol},
        )
    except ssl.SSLError as exc:
        elapsed = (time.perf_counter() - t0) * 1000
        return CheckResult(
            name="tls_handshake",
            status="fail",
            detail=f"TLS handshake failed: {exc}",
            elapsed_ms=elapsed,
            data={"host": host, "port": port, "error": str(exc), "kind": "tls_failure"},
        )
    except Exception as exc:  # noqa: BLE001
        elapsed = (time.perf_counter() - t0) * 1000
        return CheckResult(
            name="tls_handshake",
            status="fail",
            detail=f"TLS check error: {exc}",
            elapsed_ms=elapsed,
            data={"host": host, "port": port, "error": str(exc)},
        )


def check_cert(
    host: str = _DEFAULT_HOST,
    port: int = _DEFAULT_PORT,
    timeout: float = _DEFAULT_TIMEOUT,
) -> CheckResult:
    """Verify the TLS certificate for *host*:*port* using system CA bundle."""
    t0 = time.perf_counter()
    try:
        ctx = ssl.create_default_context()  # verifies certs by default

        raw = socket.create_connection((host, port), timeout=timeout)
        try:
            wrapped = ctx.wrap_socket(raw, server_hostname=host)
            cert = wrapped.getpeercert()
            # Extract subject CN or SAN for display
            subject = dict(x[0] for x in cert.get("subject", ()) if x) if cert else {}
            cn = subject.get("commonName", host)
            not_after = cert.get("notAfter", "unknown") if cert else "unknown"
            wrapped.close()
        except Exception:
            raw.close()
            raise

        elapsed = (time.perf_counter() - t0) * 1000
        return CheckResult(
            name="cert_validation",
            status="pass",
            detail=f"Certificate valid for {cn} (expires: {not_after})",
            elapsed_ms=elapsed,
            data={
                "host": host,
                "port": port,
                "common_name": cn,
                "not_after": not_after,
            },
        )
    except ssl.SSLCertVerificationError as exc:
        elapsed = (time.perf_counter() - t0) * 1000
        return CheckResult(
            name="cert_validation",
            status="fail",
            detail=f"Certificate verification failed: {exc}",
            elapsed_ms=elapsed,
            data={"host": host, "port": port, "error": str(exc), "kind": "cert_failure"},
        )
    except ssl.SSLError as exc:
        elapsed = (time.perf_counter() - t0) * 1000
        return CheckResult(
            name="cert_validation",
            status="fail",
            detail=f"SSL error during cert check: {exc}",
            elapsed_ms=elapsed,
            data={"host": host, "port": port, "error": str(exc), "kind": "tls_failure"},
        )
    except Exception as exc:  # noqa: BLE001
        elapsed = (time.perf_counter() - t0) * 1000
        return CheckResult(
            name="cert_validation",
            status="fail",
            detail=f"Cert check error: {exc}",
            elapsed_ms=elapsed,
            data={"host": host, "port": port, "error": str(exc)},
        )


def check_github_api() -> CheckResult:
    """Test GitHub API reachability by fetching the latest release endpoint.

    Lazily imports the update service configuration so this module has no
    top-level dependency on the update subsystem.
    """
    t0 = time.perf_counter()
    try:
        # Lazy import to avoid circular dependency
        from app.services.update.config import DEFAULT_CONFIG

        url = DEFAULT_CONFIG.latest_release_url
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": DEFAULT_CONFIG.user_agent,
                "Accept": "application/vnd.github+json",
            },
        )
        with urllib.request.urlopen(req, timeout=_DEFAULT_TIMEOUT) as resp:
            status = resp.status
            elapsed = (time.perf_counter() - t0) * 1000
            return CheckResult(
                name="github_api",
                status="pass",
                detail=f"GitHub API reachable (HTTP {status})",
                elapsed_ms=elapsed,
                data={"url": url, "status": status},
            )
    except urllib.error.HTTPError as exc:
        elapsed = (time.perf_counter() - t0) * 1000
        # Rate limit is a warn, not a fail (API is reachable)
        if exc.code == 403:
            return CheckResult(
                name="github_api",
                status="warn",
                detail=f"GitHub API rate-limited (HTTP {exc.code})",
                elapsed_ms=elapsed,
                data={"status": exc.code, "kind": "rate_limit"},
            )
        return CheckResult(
            name="github_api",
            status="warn",
            detail=f"GitHub API returned HTTP {exc.code}",
            elapsed_ms=elapsed,
            data={"status": exc.code, "error": str(exc)},
        )
    except urllib.error.URLError as exc:
        elapsed = (time.perf_counter() - t0) * 1000
        kind = classify_url_reason(exc.reason if hasattr(exc, "reason") else exc)
        return CheckResult(
            name="github_api",
            status="fail",
            detail=f"GitHub API unreachable: {exc.reason}",
            elapsed_ms=elapsed,
            data={"error": str(exc.reason), "kind": kind},
        )
    except Exception as exc:  # noqa: BLE001
        elapsed = (time.perf_counter() - t0) * 1000
        return CheckResult(
            name="github_api",
            status="fail",
            detail=f"GitHub API check error: {exc}",
            elapsed_ms=elapsed,
            data={"error": str(exc)},
        )


def detect_proxy() -> CheckResult:
    """Detect system proxy configuration via :func:`urllib.request.getproxies`."""
    t0 = time.perf_counter()
    try:
        proxies = urllib.request.getproxies()
        elapsed = (time.perf_counter() - t0) * 1000

        if proxies:
            # Filter out empty values
            active = {k: v for k, v in proxies.items() if v}
            if active:
                detail = "; ".join(f"{k}={v}" for k, v in active.items())
                return CheckResult(
                    name="proxy_detection",
                    status="warn",
                    detail=f"Proxy configured: {detail}",
                    elapsed_ms=elapsed,
                    data={"proxies": active, "proxy_detected": True},
                )

        return CheckResult(
            name="proxy_detection",
            status="pass",
            detail="No proxy configured (direct connection)",
            elapsed_ms=elapsed,
            data={"proxies": {}, "proxy_detected": False},
        )
    except Exception as exc:  # noqa: BLE001
        elapsed = (time.perf_counter() - t0) * 1000
        return CheckResult(
            name="proxy_detection",
            status="warn",
            detail=f"Proxy detection error: {exc}",
            elapsed_ms=elapsed,
            data={"error": str(exc)},
        )


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------

def run_network_diagnostics() -> list[CheckResult]:
    """Run all network diagnostic checks and return the results."""
    results: list[CheckResult] = []

    results.append(check_dns())
    results.append(check_tcp())
    results.append(check_tls())
    results.append(check_cert())
    results.append(check_github_api())
    results.append(detect_proxy())

    return results
