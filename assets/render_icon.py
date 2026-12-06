"""Regenerate inpulse.ico from the editable SVG using the build venv."""

from pathlib import Path
from struct import pack
import sys

from PySide6.QtCore import QByteArray, QBuffer, QIODevice, QRectF
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app_icon import ICON_SIZES


source = Path(__file__).with_name("inpulse.svg")
renderer = QSvgRenderer(str(source))
if not renderer.isValid():
    raise SystemExit("Invalid SVG icon")

directory = bytearray(pack("<HHH", 0, 1, len(ICON_SIZES)))
frames = bytearray()
offset = len(directory) + 16 * len(ICON_SIZES)
for size in ICON_SIZES:
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(0)
    painter = QPainter(image)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    if not image.save(buffer, "PNG"):
        raise SystemExit(f"Could not render {size}px icon")
    buffer.close()
    edge = size % 256
    directory.extend(pack("<BBBBHHII", edge, edge, 0, 0, 1, 32, data.size(), offset + len(frames)))
    frames.extend(bytes(data))
source.with_suffix(".ico").write_bytes(directory + frames)
