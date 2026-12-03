"""Reproducible TC-03 / E02 local serving environment verification script."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import importlib.metadata as importlib_meta
import json
from pathlib import Path
import sys
import time


class _ProcessMemoryCounters(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def _get_rss_bytes() -> tuple[int, int]:
    """Return (current_rss_bytes, peak_rss_bytes); POSIX platforms report ru_maxrss peak."""
    if sys.platform != "win32":
        import resource

        usage = resource.getrusage(resource.RUSAGE_SELF)
        peak = int(usage.ru_maxrss) if sys.platform == "darwin" else int(usage.ru_maxrss) * 1024
        return peak, peak

    counters = _ProcessMemoryCounters()
    counters.cb = ctypes.sizeof(_ProcessMemoryCounters)
    kernel32 = ctypes.windll.kernel32
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    psapi = ctypes.windll.psapi
    psapi.GetProcessMemoryInfo.argtypes = [
        wintypes.HANDLE,
        ctypes.POINTER(_ProcessMemoryCounters),
        wintypes.DWORD,
    ]
    psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
    ok = psapi.GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(counters), counters.cb)
    if not ok:
        raise ctypes.WinError()
    return int(counters.WorkingSetSize), int(counters.PeakWorkingSetSize)


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    for rel in ("packages/domain", "packages/features", "services/api"):
        p = str(root / rel)
        if p not in sys.path:
            sys.path.insert(0, p)

    rss_before, _ = _get_rss_bytes()
    t0 = time.perf_counter()

    from fraudshield_serving import BundleRuntime  # noqa: PLC0415

    t_import = time.perf_counter()
    runtime = BundleRuntime(environment="local")
    runtime.activate_from_directory(root / "artifacts" / "manifests" / "g0b_poc_two_tree_v1")
    t_load = time.perf_counter()

    res_v04 = runtime.score_features({"amount": 100000.0, "prior_count_24h": 3}, review_slots_available=1)
    t_score = time.perf_counter()
    rss_after, peak_rss = _get_rss_bytes()

    assert res_v04.status == "SCORED"
    assert res_v04.raw_margin is not None and abs(res_v04.raw_margin - 2.0) <= 1e-6
    assert res_v04.probability is not None and abs(res_v04.probability - 0.8807970779778823) <= 1e-6
    assert res_v04.action == "REVIEW"

    import xgboost as xgb  # noqa: PLC0415

    site_packages = Path(xgb.__file__).resolve().parent.parent
    pkg_sizes: list[tuple[str, int]] = []
    for entry in sorted(site_packages.iterdir()):
        if entry.name.startswith("pip") or entry.name.startswith("_virtualenv"):
            continue
        size_b = sum(f.stat().st_size for f in entry.rglob("*") if f.is_file()) if entry.is_dir() else entry.stat().st_size
        pkg_sizes.append((entry.name, size_b))

    total_bytes = sum(sz for _, sz in pkg_sizes)
    licenses = []
    for dist in sorted(
        importlib_meta.distributions(),
        key=lambda d: (d.metadata.get("Name") or d.name or "").lower(),
    ):
        dist_name = dist.metadata.get("Name") or dist.name or "UNKNOWN"
        if dist_name.lower() == "pip":
            continue
        raw_license_lines = (dist.metadata.get("License") or "").splitlines()
        lic = dist.metadata.get("License-Expression") or (raw_license_lines[0].strip() if raw_license_lines else "")
        licenses.append({"name": dist_name, "version": dist.version, "license": lic or "UNSPECIFIED"})

    report = {
        "python_version": sys.version.split()[0],
        "platform": sys.platform,
        "executable": sys.executable,
        "xgboost_version": xgb.__version__,
        "scipy_loaded": "scipy" in sys.modules,
        "import_ms": round((t_import - t0) * 1000.0, 2),
        "bundle_load_ms": round((t_load - t_import) * 1000.0, 2),
        "first_score_ms": round((t_score - t_load) * 1000.0, 2),
        "rss_before_mb": round(rss_before / 1048576.0, 2),
        "rss_after_mb": round(rss_after / 1048576.0, 2),
        "peak_rss_mb": round(peak_rss / 1048576.0, 2),
        "site_packages_bytes": total_bytes,
        "site_packages_mb_binary": round(total_bytes / 1048576.0, 2),
        "site_packages_mb_decimal": round(total_bytes / 1_000_000.0, 2),
        "top_packages_mb": [
            {"name": name, "mb_binary": round(sz / 1048576.0, 2)}
            for name, sz in sorted(pkg_sizes, key=lambda x: x[1], reverse=True)[:12]
        ],
        "distributions_count": len(licenses),
        "licenses": licenses,
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
