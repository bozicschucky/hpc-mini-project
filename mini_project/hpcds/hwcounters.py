"""Linux ``perf_event_open`` counters via ctypes (user-space events only).

Needs ``/proc/sys/kernel/perf_event_paranoid`` <= 2; no root required.  When
the syscall is not permitted ``available()`` returns ``False`` and ``count()``
returns ``None``.
"""

from __future__ import annotations

import ctypes
import os
import struct

EVENTS = {
    "instructions": 1,
    "cache_misses": 3,
}

_PERF_TYPE_HARDWARE = 0
_ATTR_SIZE = 128
_IOC_ENABLE, _IOC_DISABLE, _IOC_RESET = 0x2400, 0x2401, 0x2403
_SYS_PERF_EVENT_OPEN = 298  # x86_64

_libc = ctypes.CDLL("libc.so.6", use_errno=True)


def _open(config):
    attr = bytearray(_ATTR_SIZE)
    struct.pack_into("<I", attr, 0, _PERF_TYPE_HARDWARE)
    struct.pack_into("<I", attr, 4, _ATTR_SIZE)
    struct.pack_into("<Q", attr, 8, config)
    # disabled, exclude_kernel, exclude_hv
    struct.pack_into("<Q", attr, 40, (1 << 0) | (1 << 5) | (1 << 6))
    fd = _libc.syscall(_SYS_PERF_EVENT_OPEN, bytes(attr), 0, -1, -1, 0)
    if fd < 0:
        errno = ctypes.get_errno()
        raise OSError(errno, os.strerror(errno))
    return fd


def available():
    try:
        os.close(_open(EVENTS["instructions"]))
    except OSError:
        return False
    return True


def count(fn, *args, **kwargs):
    """Run ``fn`` once and return the counter deltas, or ``None``."""
    fds = {}
    try:
        for name, config in EVENTS.items():
            fds[name] = _open(config)
    except OSError:
        for fd in fds.values():
            os.close(fd)
        return None

    try:
        for fd in fds.values():
            _libc.ioctl(fd, _IOC_RESET, 0)
            _libc.ioctl(fd, _IOC_ENABLE, 0)
        fn(*args, **kwargs)
        for fd in fds.values():
            _libc.ioctl(fd, _IOC_DISABLE, 0)
        return {name: struct.unpack("<Q", os.read(fd, 8))[0] for name, fd in fds.items()}
    finally:
        for fd in fds.values():
            os.close(fd)
