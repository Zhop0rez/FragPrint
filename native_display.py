"""Use the installed Parsec adapter for a single recording session."""
import ctypes as ct
from ctypes import wintypes as wt
import threading
import time
import uuid

from i18n import local

GUID = (ct.c_ubyte * 16).from_buffer_copy(uuid.UUID('00b41627-04c4-429e-a26e-0265cf50c8fa').bytes_le)
kernel = ct.WinDLL('kernel32', use_last_error=True)
kernel.CreateFileW.restype = wt.HANDLE
kernel.CreateFileW.argtypes = [wt.LPCWSTR, wt.DWORD, wt.DWORD, ct.c_void_p, wt.DWORD, wt.DWORD, wt.HANDLE]
kernel.DeviceIoControl.argtypes = [wt.HANDLE, wt.DWORD, ct.c_void_p, wt.DWORD, ct.c_void_p, wt.DWORD, ct.POINTER(wt.DWORD), ct.c_void_p]
kernel.CloseHandle.argtypes = [wt.HANDLE]


def device_path():
    cfg = ct.windll.cfgmgr32
    size = wt.ULONG()
    if cfg.CM_Get_Device_Interface_List_SizeW(ct.byref(size), ct.byref(GUID), None, 0) or size.value < 2:
        return ''
    paths = ct.create_unicode_buffer(size.value)
    if cfg.CM_Get_Device_Interface_ListW(ct.byref(GUID), None, paths, size, 0):
        return ''
    return paths.value


class DisplayDevice(ct.Structure):
    _fields_ = [('size', wt.DWORD), ('name', wt.WCHAR * 32), ('label', wt.WCHAR * 128),
                ('flags', wt.DWORD), ('id', wt.WCHAR * 128), ('key', wt.WCHAR * 128)]


def parsec_monitor(name):
    device = DisplayDevice()
    device.size = ct.sizeof(device)
    return bool(ct.windll.user32.EnumDisplayDevicesW(name, 0, ct.byref(device), 0)
                and 'PSCCDD' in device.id.upper())


def fit_monitor(name, width, height):
    # DEVMODEW public header. Request only pixel dimensions on this display.
    user = ct.windll.user32
    modes = []
    index = 0
    while True:
        mode = ct.create_string_buffer(220)
        ct.c_ushort.from_buffer(mode, 68).value = len(mode)
        if not user.EnumDisplaySettingsW(name, index, mode):
            break
        w, h = (wt.DWORD.from_buffer(mode, offset).value for offset in (172, 176))
        if w >= width and h >= height:
            modes.append((w * h, w, h))
        index += 1
    if not modes:
        return False
    _, w, h = min(modes)
    wt.DWORD.from_buffer(mode, 72).value = 0x180000
    wt.DWORD.from_buffer(mode, 172).value = w
    wt.DWORD.from_buffer(mode, 176).value = h
    return user.ChangeDisplaySettingsExW(name, mode, None, 0, None) == 0


class NativeDisplay:
    def __init__(self, log, cancel):
        self.log, self.cancel = log, cancel
        self.handle = self.index = self.worker = None
        self.done = threading.Event()

    def control(self, code, payload=b''):
        data = ct.create_string_buffer(payload, 32)
        result, count = wt.DWORD(), wt.DWORD()
        if not kernel.DeviceIoControl(self.handle, code, data, len(data), ct.byref(result), 4, ct.byref(count), None):
            raise ct.WinError(ct.get_last_error())
        return result.value

    def heartbeat(self):
        while not self.done.wait(.05):
            try:
                self.control(0x22a00c)
            except OSError as error:
                self.log(str(error))
                break

    def connect(self, width, height):
        from virtual_display import monitors
        path = device_path()
        if not path:
            raise RuntimeError(local('Установи драйвер виртуального экрана в разделе «Камера».',
                                     'Install the virtual display driver under Camera.',
                                     'Встанови драйвер віртуального екрана в розділі «Камера».'))
        before = monitors()
        if self.cancel():
            raise InterruptedError
        handle = kernel.CreateFileW(path, 0xc0000000, 3, None, 3, 0, None)
        if handle == ct.c_void_p(-1).value:
            raise ct.WinError(ct.get_last_error())
        self.handle = handle
        index = self.control(0x22e004)
        if index > 15:
            raise RuntimeError('Parsec VDD: invalid monitor index')
        self.index = index
        self.control(0x22a00c)
        self.worker = threading.Thread(target=self.heartbeat, daemon=True)
        self.worker.start()
        resized = False
        for _ in range(60):
            if self.cancel():
                raise InterruptedError
            active = monitors()
            candidates = [name for name in active.keys() - before.keys() if parsec_monitor(name)]
            if len(candidates) == 1 and before.keys() <= active.keys():
                name = candidates[0]
                x, y, w, h, primary = active[name]
                if primary or any(x < px+pw and x+w > px and y < py+ph and y+h > py
                                  for other, (px,py,pw,ph,_) in active.items() if other != name):
                    break
                if w >= width and h >= height:
                    self.log(f'Parsec VDD {index}: {name} {w}×{h}')
                    return [x, y]
                if not resized:
                    resized = fit_monitor(name, width, height)
                    if not resized:
                        break
            time.sleep(.2)
        raise RuntimeError(local('Windows не предоставила отдельный экран нужного размера.',
                                 'Windows did not provide an extended display of the requested size.',
                                 'Windows не надала окремий екран потрібного розміру.'))

    def close(self):
        if self.handle is None:
            return
        self.done.set()
        if self.worker:
            self.worker.join()
        try:
            if self.index is not None:
                self.control(0x22a008, self.index.to_bytes(2, 'big'))
        finally:
            kernel.CloseHandle(self.handle)
            self.handle = self.index = None
