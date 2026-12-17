"""Alt süreçleri uygulamaya bağlama (F14.1, yalnız Windows).

Windows'ta ana süreç ölünce başlattığı süreçler yaşamaya devam eder. Konsol penceresi çarpıyla
kapatılırsa ya da uygulama çökerse llama-server GPU belleğini ve portunu tutmayı sürdürür; bir
sonraki açılışta model yüklenemez. Windows'un "Job Object" özelliği bunu çözer: süreçler bir işe
eklenir ve işin tutamacı kapanınca (uygulama hangi sebeple biterse bitsin) hepsi kapatılır.
Kurulamazsa yalnız günlüğe yazılır; uygulama normal kapanışta süreçleri zaten kendisi durdurur.
"""

import ctypes
import logging
import subprocess
import sys
from functools import cache
from typing import Any

logger = logging.getLogger(__name__)

_EXTENDED_LIMIT_INFORMATION = 9
_KILL_ON_JOB_CLOSE = 0x2000


class _BasicLimits(ctypes.Structure):
    _fields_ = (
        ("PerProcessUserTimeLimit", ctypes.c_int64),
        ("PerJobUserTimeLimit", ctypes.c_int64),
        ("LimitFlags", ctypes.c_uint32),
        ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t),
        ("ActiveProcessLimit", ctypes.c_uint32),
        ("Affinity", ctypes.c_size_t),
        ("PriorityClass", ctypes.c_uint32),
        ("SchedulingClass", ctypes.c_uint32),
    )


class _ExtendedLimits(ctypes.Structure):
    _fields_ = (
        ("BasicLimitInformation", _BasicLimits),
        ("IoInfo", ctypes.c_uint64 * 6),
        ("ProcessMemoryLimit", ctypes.c_size_t),
        ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t),
        ("PeakJobMemoryUsed", ctypes.c_size_t),
    )


@cache
def _job() -> tuple[Any, int] | None:
    """(kernel32, iş tutamacı). Tutamaç bilerek hiç kapatılmaz: süreçle birlikte kapanır."""
    if sys.platform != "win32":
        return None
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateJobObjectW.restype = ctypes.c_void_p
    kernel32.CreateJobObjectW.argtypes = (ctypes.c_void_p, ctypes.c_wchar_p)
    kernel32.SetInformationJobObject.argtypes = (
        ctypes.c_void_p,
        ctypes.c_int,
        ctypes.c_void_p,
        ctypes.c_uint32,
    )
    kernel32.AssignProcessToJobObject.argtypes = (ctypes.c_void_p, ctypes.c_void_p)
    handle = kernel32.CreateJobObjectW(None, None)
    limits = _ExtendedLimits()
    limits.BasicLimitInformation.LimitFlags = _KILL_ON_JOB_CLOSE
    if not handle or not kernel32.SetInformationJobObject(
        handle, _EXTENDED_LIMIT_INFORMATION, ctypes.byref(limits), ctypes.sizeof(limits)
    ):
        logger.warning("Job Object kurulamadı (hata %s)", ctypes.get_last_error())
        return None
    return kernel32, int(handle)


def bind_to_parent(process: "subprocess.Popen[bytes]") -> bool:
    """Süreci uygulamanın ömrüne bağlar. Dönen değer: bağlandı mı."""
    handle = getattr(process, "_handle", None)  # Windows'ta Popen'ın süreç tutamacı
    job = _job() if handle is not None else None
    if job is None:
        return False
    kernel32, job_handle = job
    if not kernel32.AssignProcessToJobObject(job_handle, int(handle or 0)):
        logger.warning("Süreç işe bağlanamadı (hata %s)", ctypes.get_last_error())
        return False
    return True
