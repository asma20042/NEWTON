"""Small Windows privacy guards. No privilege changes or persistence."""
import ctypes
import sys

def interactive_desktop():
    """Fail closed if the Windows input desktop is not the normal user desktop."""
    if sys.platform != "win32":
        return True
    try:
        user = ctypes.WinDLL("user32", use_last_error=True)
        user.OpenInputDesktop.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
        user.OpenInputDesktop.restype = ctypes.c_void_p
        user.GetUserObjectInformationW.argtypes = [ctypes.c_void_p, ctypes.c_int,
            ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32)]
        user.GetUserObjectInformationW.restype = ctypes.c_int
        user.CloseDesktop.argtypes = [ctypes.c_void_p]
        user.CloseDesktop.restype = ctypes.c_int
        desktop = user.OpenInputDesktop(0, False, 0x0001)
        if not desktop:
            return False
        try:
            buf = ctypes.create_unicode_buffer(260)
            needed = ctypes.c_uint32()
            if not user.GetUserObjectInformationW(desktop, 2, ctypes.byref(buf),
                                                  ctypes.sizeof(buf), ctypes.byref(needed)):
                return False
            return buf.value.casefold() == "default"
        finally:
            user.CloseDesktop(desktop)
    except (OSError, AttributeError, ValueError):
        return False

def claim_instance():
    """Return release callback, or None if another process owns the guard."""
    if sys.platform != "win32":
        return lambda: None
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
    kernel.CreateMutexW.restype = ctypes.c_void_p
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    kernel.CloseHandle.restype = ctypes.c_int
    handle = kernel.CreateMutexW(None, False, r"Local\NEWTON_Desktop_Companion")
    error = ctypes.get_last_error()
    if not handle:
        return None
    if error == 183:
        kernel.CloseHandle(handle)
        return None
    return lambda: kernel.CloseHandle(handle)
