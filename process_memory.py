# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Peak resident process memory from native OS counters, without extra packages."""
import sys


def peak_resident_memory():
    """Return (bytes or None, counter description); includes process startup."""
    if sys.platform == 'win32':
        import ctypes
        from ctypes import wintypes

        class ProcessMemoryCounters(ctypes.Structure):
            _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD)] + [
                (name, ctypes.c_size_t) for name in (
                    'PeakWorkingSetSize', 'WorkingSetSize', 'QuotaPeakPagedPoolUsage',
                    'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage',
                    'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage')
            ]

        try:
            kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
            psapi = ctypes.WinDLL('psapi', use_last_error=True)
            current = kernel32.GetCurrentProcess
            current.argtypes = []
            current.restype = wintypes.HANDLE
            get_memory = psapi.GetProcessMemoryInfo
            get_memory.argtypes = [wintypes.HANDLE, ctypes.POINTER(ProcessMemoryCounters), wintypes.DWORD]
            get_memory.restype = wintypes.BOOL
            counters = ProcessMemoryCounters()
            counters.cb = ctypes.sizeof(counters)
            if get_memory(current(), ctypes.byref(counters), counters.cb) and counters.PeakWorkingSetSize:
                return int(counters.PeakWorkingSetSize), 'Windows PeakWorkingSetSize (bytes)'
        except (OSError, AttributeError):
            pass
        return None, 'Windows peak working set unavailable'
    if sys.platform.startswith('linux') or sys.platform == 'darwin':
        import resource
        try:
            raw = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            multiplier = 1 if sys.platform == 'darwin' else 1024
            if raw > 0:
                return int(raw * multiplier), 'ru_maxrss (macOS bytes)' if multiplier == 1 else 'ru_maxrss (Linux KiB converted to bytes)'
        except (OSError, ValueError):
            pass
        return None, 'ru_maxrss unavailable'
    return None, 'Unsupported platform'


def process_memory_report():
    peak, counter = peak_resident_memory()
    return {'peak_resident_mib': round(peak / 1024**2, 2) if peak is not None else None,
            'counter': counter,
            'scope': 'Benchmark process lifetime, including imports and optional exports; excludes browser and other processes.'}
