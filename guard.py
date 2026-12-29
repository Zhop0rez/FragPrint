"""Tie only the verified offline replay process to FragPrint's Windows lifetime."""
import ctypes as ct
from ctypes import wintypes as wt
import json
from pathlib import Path
import re
import uuid

import psutil

import storage

kernel = ct.WinDLL('kernel32', use_last_error=True)
kernel.CreateJobObjectW.restype = wt.HANDLE
kernel.OpenProcess.restype = wt.HANDLE
kernel.CloseHandle.argtypes = [wt.HANDLE]
kernel.AssignProcessToJobObject.argtypes = [wt.HANDLE, wt.HANDLE]
kernel.SetInformationJobObject.argtypes = [wt.HANDLE, ct.c_int, ct.c_void_p, wt.DWORD]


def verify(proc, exe, port):
    cmd = proc.cmdline()
    if (not proc.is_running() or Path(proc.exe()).resolve() != Path(exe).resolve()
            or '-insecure' not in cmd or '-afxDisableSteamStorage' not in cmd
            or not any(a == '-netconport' and b == str(port) for a, b in zip(cmd, cmd[1:]))):
        raise RuntimeError('CS2 · -insecure / PID / netconport')


def bind(proc, exe, port):
    # JOBOBJECT_EXTENDED_LIMIT_INFORMATION, Windows x64, LimitFlags at offset 16.
    job = kernel.CreateJobObjectW(None, None)
    if not job:
        raise ct.WinError(ct.get_last_error())
    handle = None
    try:
        limits = ct.create_string_buffer(144)
        wt.DWORD.from_buffer(limits, 16).value = 0x2000  # KILL_ON_JOB_CLOSE
        if not kernel.SetInformationJobObject(job, 9, limits, len(limits)):
            raise ct.WinError(ct.get_last_error())
        handle = kernel.OpenProcess(0x101, False, proc.pid)
        if not handle:
            raise ct.WinError(ct.get_last_error())
        verify(proc, exe, port)
        if not kernel.AssignProcessToJobObject(job, handle):
            raise ct.WinError(ct.get_last_error())
        return job
    except BaseException:
        kernel.CloseHandle(job)
        raise
    finally:
        if handle:
            kernel.CloseHandle(handle)


class Journal:
    def __init__(self):
        self.path = storage.ROOT / 'temp' / ('capture-' + uuid.uuid4().hex + '.json')
        self.entries = []
        self.owner = psutil.Process()

    def track(self, name):
        self.entries.append(name)
        temp = self.path.with_suffix('.tmp')
        temp.write_text(json.dumps([self.owner.pid, self.owner.create_time(), self.entries]))
        temp.replace(self.path)

    def close(self):
        if self.path.exists():
            clean(self.path, self.entries)


def clean(path, entries):
    game = storage.game()
    for name in entries:
        if not isinstance(name, str):
            continue
        if re.fullmatch(r'ff_[0-9a-f]{32}\.dem', name) and game:
            file = game / 'csgo/replays' / name
            if file.resolve() == file:
                file.unlink(missing_ok=True)
        elif re.fullmatch(r'ff[0-9a-f]{10}', name):
            folder = storage.ROOT / 'temp' / name
            if folder.resolve() != folder:
                continue
            for file in [folder / 'raw.mp4', *folder.glob('take*/*.wav')]:
                if file.resolve() == file and file.name in ('raw.mp4', 'audio.wav', 'movie.wav'):
                    file.unlink(missing_ok=True)
            for take in folder.glob('take*'):
                if take.resolve() == take and take.is_dir() and not any(take.iterdir()):
                    take.rmdir()
            if folder.is_dir() and not any(folder.iterdir()):
                folder.rmdir()
    path.unlink(missing_ok=True)


def recover():
    for path in (storage.ROOT / 'temp').glob('capture-*.json'):
        if path.resolve() != path:
            continue
        try:
            pid, started, names = json.loads(path.read_text())
            try:
                if psutil.Process(pid).create_time() == started:
                    continue
            except psutil.NoSuchProcess:
                pass
            if isinstance(names, list):
                clean(path, names)
        except (OSError, ValueError, TypeError, psutil.Error):
            continue
