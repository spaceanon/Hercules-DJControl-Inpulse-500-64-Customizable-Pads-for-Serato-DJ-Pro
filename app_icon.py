"""Use the Windows icon's PNG frames through Qt's built-in PNG decoder."""

from pathlib import Path
from struct import iter_unpack, unpack_from

from PySide6.QtGui import QIcon, QPixmap


ICON_PATH = Path(__file__).resolve().with_name("assets") / "inpulse.ico"
ICON_SIZES = (16, 24, 32, 48, 64, 128, 256)


def icon_frames(data):
    if len(data) < 6 + 16 * len(ICON_SIZES):
        raise ValueError("Incomplete Inpulse Extended icon")
    reserved, image_type, count = unpack_from("<HHH", data)
    if (reserved, image_type, count) != (0, 1, len(ICON_SIZES)):
        raise ValueError("Invalid Inpulse Extended icon directory")
    directory_end = 6 + 16 * count
    sizes = []
    frames = []
    for width, height, _, _, _, _, length, offset in iter_unpack("<BBBBHHII", data[6:directory_end]):
        size = width or 256
        frame = data[offset:offset + length]
        if (height or 256) != size or offset != directory_end or len(frame) != length:
            raise ValueError("Invalid Inpulse Extended icon frame")
        if (len(frame) < 24 or not frame.startswith(b"\x89PNG\r\n\x1a\n")
                or unpack_from(">II", frame, 16) != (size, size)):
            raise ValueError("Invalid Inpulse Extended PNG frame")
        sizes.append(size)
        frames.append(frame)
        directory_end += length
    if tuple(sizes) != ICON_SIZES or directory_end != len(data):
        raise ValueError("Incomplete Inpulse Extended icon")
    return frames


def application_icon():
    icon = QIcon()
    for frame in icon_frames(ICON_PATH.read_bytes()):
        pixmap = QPixmap()
        if not pixmap.loadFromData(frame, "PNG"):
            raise ValueError("Could not decode the Inpulse Extended icon")
        icon.addPixmap(pixmap)
    return icon
