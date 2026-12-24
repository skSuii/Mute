"""Pure-python PNG writer (RGB / RGBA) + tiny helpers. No external deps beyond numpy."""
import struct
import zlib
import numpy as np


def write_png(path, arr):
    """arr: HxWx3 or HxWx4 uint8 array."""
    arr = np.ascontiguousarray(arr.astype(np.uint8))
    h, w, c = arr.shape
    color_type = 2 if c == 3 else 6
    raw = b"".join(b"\x00" + arr[y].tobytes() for y in range(h))

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, color_type, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def hex_rgb(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def hex_arr(h):
    return np.array(hex_rgb(h), dtype=np.uint8)


def upscale(arr, k):
    return np.repeat(np.repeat(arr, k, axis=0), k, axis=1)
