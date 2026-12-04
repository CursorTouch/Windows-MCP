"""Isolated PrintWindow call. The parent can stop a blocked render."""

import ctypes
import sys
from ctypes import wintypes


class _BitmapInfo(ctypes.Structure):
    """BITMAPINFOHEADER and room for the color table that GetDIBits may write."""

    _fields_ = [
        ("size", wintypes.DWORD),
        ("width", wintypes.LONG),
        ("height", wintypes.LONG),
        ("planes", wintypes.WORD),
        ("bit_count", wintypes.WORD),
        ("compression", wintypes.DWORD),
        ("image_size", wintypes.DWORD),
        ("x_pixels_per_meter", wintypes.LONG),
        ("y_pixels_per_meter", wintypes.LONG),
        ("colors_used", wintypes.DWORD),
        ("colors_important", wintypes.DWORD),
        ("colors", wintypes.DWORD * 4),
    ]


_user32 = ctypes.WinDLL("user32", use_last_error=True)
_gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
_user32.GetDC.argtypes = [wintypes.HWND]
_user32.GetDC.restype = wintypes.HDC
_user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
_user32.PrintWindow.argtypes = [wintypes.HWND, wintypes.HDC, wintypes.UINT]
_gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
_gdi32.CreateCompatibleDC.restype = wintypes.HDC
_gdi32.CreateCompatibleBitmap.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
_gdi32.CreateCompatibleBitmap.restype = wintypes.HBITMAP
_gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
_gdi32.SelectObject.restype = wintypes.HGDIOBJ
_gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
_gdi32.DeleteDC.argtypes = [wintypes.HDC]
_gdi32.GetDIBits.argtypes = [
    wintypes.HDC,
    wintypes.HBITMAP,
    wintypes.UINT,
    wintypes.UINT,
    ctypes.c_void_p,
    ctypes.POINTER(_BitmapInfo),
    wintypes.UINT,
]


def _print_window(handle: int, width: int, height: int) -> bytes | None:
    """Return top-down BGRX pixels, or None when the window cannot draw."""
    if width <= 0 or height <= 0:
        return None
    screen_dc = _user32.GetDC(None)
    if not screen_dc:
        return None
    memory_dc = _gdi32.CreateCompatibleDC(screen_dc)
    bitmap = _gdi32.CreateCompatibleBitmap(screen_dc, width, height)
    try:
        if not memory_dc or not bitmap:
            return None
        previous = _gdi32.SelectObject(memory_dc, bitmap)
        if not previous:
            return None
        try:
            drawn = _user32.PrintWindow(handle, memory_dc, 2)
        finally:
            _gdi32.SelectObject(memory_dc, previous)
        if not drawn:
            return None
        info = _BitmapInfo(width=width, height=-height, planes=1, bit_count=32)  # Top row first.
        info.size = _BitmapInfo.colors.offset
        pixels = ctypes.create_string_buffer(width * height * 4)
        if _gdi32.GetDIBits(memory_dc, bitmap, 0, height, pixels, ctypes.byref(info), 0) != height:
            return None
        return pixels.raw
    finally:
        if bitmap:
            _gdi32.DeleteObject(bitmap)
        if memory_dc:
            _gdi32.DeleteDC(memory_dc)
        if screen_dc:
            _user32.ReleaseDC(None, screen_dc)


if __name__ == "__main__":
    _user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
    pixels = _print_window(*(int(arg) for arg in sys.argv[1:]))
    if pixels is not None:
        sys.stdout.buffer.write(pixels)
