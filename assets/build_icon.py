"""Generate a super cute high-DPI Catppuccin Macchiato space-kitty multi-size Windows .ico."""

from __future__ import annotations

import math
import struct
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import QApplication


def draw_star(p: QPainter, cx: float, cy: float, r_outer: float, r_inner: float, color: QColor) -> None:
    """Draw a cute 4-point pastel twinkle star."""
    path = QPainterPath()
    pts = []
    for i in range(8):
        ang = i * (math.pi / 4.0) - math.pi / 2.0
        r = r_outer if i % 2 == 0 else r_inner
        pts.append(QPointF(cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    path.moveTo(pts[0])
    for pt in pts[1:]:
        path.lineTo(pt)
    path.closeSubpath()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(color)
    p.drawPath(path)


def render_kitty_icon(size: int = 512) -> QImage:
    img = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)

    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

    s = size / 512.0
    p.scale(s, s)

    # ------------------------------------------------------------------
    # 1. Outer Rounded Squircle Cosmic Badge (#24273A -> #181926)
    # ------------------------------------------------------------------
    badge_rect = QRectF(24, 24, 464, 464)
    badge_path = QPainterPath()
    badge_path.addRoundedRect(badge_rect, 118, 118)

    # Soft drop shadow glow behind badge
    for i in range(4):
        p.setPen(QPen(QColor(198, 160, 246, 20 - i * 4), 10 + i * 6))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(badge_path)

    # Cosmic gradient fill
    bg_grad = QLinearGradient(24, 24, 488, 488)
    bg_grad.setColorAt(0.0, QColor("#2A2E47"))
    bg_grad.setColorAt(0.55, QColor("#202336"))
    bg_grad.setColorAt(1.0, QColor("#161826"))
    p.fillPath(badge_path, QBrush(bg_grad))

    # Clip inner cosmic details to badge
    p.save()
    p.setClipPath(badge_path)

    # Soft nebula aura behind kitty
    neb1 = QRadialGradient(170, 175, 220)
    neb1.setColorAt(0.0, QColor(245, 194, 231, 56))
    neb1.setColorAt(1.0, QColor(245, 194, 231, 0))
    p.fillRect(0, 0, 512, 512, QBrush(neb1))

    neb2 = QRadialGradient(365, 345, 210)
    neb2.setColorAt(0.0, QColor(138, 173, 244, 62))
    neb2.setColorAt(1.0, QColor(138, 173, 244, 0))
    p.fillRect(0, 0, 512, 512, QBrush(neb2))

    # Tiny crescent moon (top-left)
    moon_outer = QPainterPath()
    moon_outer.addEllipse(QPointF(108, 108), 26, 26)
    moon_cut = QPainterPath()
    moon_cut.addEllipse(QPointF(120, 99), 22, 22)
    crescent = moon_outer.subtracted(moon_cut)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#EED49F"))
    p.drawPath(crescent)

    # Twinkling pastel stars
    draw_star(p, 405, 104, 22, 6.5, QColor("#F5C2E7"))
    draw_star(p, 434, 152, 13, 4.0, QColor("#8BD5CA"))
    draw_star(p, 84, 195, 14, 4.2, QColor("#B7BDF8"))
    draw_star(p, 418, 222, 10, 3.2, QColor("#EED49F"))
    p.setBrush(QColor(202, 211, 245, 185))
    for dx, dy, r in ((160, 74, 4.5), (348, 76, 4.0), (92, 270, 3.8), (430, 290, 4.2)):
        p.drawEllipse(QPointF(dx, dy), r, r)

    # ------------------------------------------------------------------
    # 2. Kawaii Sakura-Pink Kitty (#F5C2E7)
    # ------------------------------------------------------------------
    # Cute rounded cat ears + plump chibi head
    head_grad = QLinearGradient(256, 95, 256, 330)
    head_grad.setColorAt(0.0, QColor("#FCE2F3"))
    head_grad.setColorAt(0.55, QColor("#F5C2E7"))
    head_grad.setColorAt(1.0, QColor("#E5A8D8"))

    # Left ear
    ear_l = QPainterPath()
    ear_l.moveTo(132, 212)
    ear_l.quadTo(118, 114, 152, 100)
    ear_l.quadTo(186, 90, 222, 150)
    ear_l.closeSubpath()

    # Right ear
    ear_r = QPainterPath()
    ear_r.moveTo(380, 212)
    ear_r.quadTo(394, 114, 360, 100)
    ear_r.quadTo(326, 90, 290, 150)
    ear_r.closeSubpath()

    # Main chubby head
    head_path = QPainterPath()
    head_path.addEllipse(QRectF(122, 134, 268, 214))

    kitty_silhouette = head_path.united(ear_l).united(ear_r)
    p.setPen(QPen(QColor("#C6A0F6"), 6.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(QBrush(head_grad))
    p.drawPath(kitty_silhouette)

    # Inner ear soft peach-mauve triangles
    in_ear_l = QPainterPath()
    in_ear_l.moveTo(148, 185)
    in_ear_l.quadTo(143, 132, 160, 124)
    in_ear_l.quadTo(178, 120, 198, 155)
    in_ear_l.closeSubpath()

    in_ear_r = QPainterPath()
    in_ear_r.moveTo(364, 185)
    in_ear_r.quadTo(369, 132, 352, 124)
    in_ear_r.quadTo(334, 120, 314, 155)
    in_ear_r.closeSubpath()

    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#E38BB5"))
    p.drawPath(in_ear_l)
    p.drawPath(in_ear_r)

    # Cute forehead stripe tufts (3 soft lavender-pink marks)
    p.setBrush(QColor(198, 160, 246, 135))
    p.drawRoundedRect(QRectF(248, 146, 16, 26), 8, 8)
    p.drawRoundedRect(QRectF(224, 152, 13, 20), 6.5, 6.5)
    p.drawRoundedRect(QRectF(275, 152, 13, 20), 6.5, 6.5)

    # Rosy oval cheeks
    p.setBrush(QColor(237, 135, 150, 145))
    p.drawEllipse(QRectF(146, 244, 40, 22))
    p.drawEllipse(QRectF(326, 244, 40, 22))

    # Big glossy kawaii eyes
    for ex in (198.0, 314.0):
        # Eye base
        p.setBrush(QColor("#24273A"))
        p.drawEllipse(QPointF(ex, 228), 24, 27)
        # Subtle cosmic lavender lower iris glow
        iris = QRadialGradient(ex, 240, 18)
        iris.setColorAt(0.0, QColor(138, 173, 244, 170))
        iris.setColorAt(1.0, QColor(138, 173, 244, 0))
        p.setBrush(QBrush(iris))
        p.drawEllipse(QPointF(ex, 236), 16, 14)
        # Big sparkle highlight (top-left)
        p.setBrush(QColor("#FFFFFF"))
        p.drawEllipse(QPointF(ex - 8, 217), 8.5, 9.5)
        # Mini sparkle (bottom-right)
        p.drawEllipse(QPointF(ex + 8, 238), 4.0, 4.0)

    # Tiny cute nose + ":3" kitty smile
    p.setBrush(QColor("#ED8796"))
    nose = QPainterPath()
    nose.moveTo(249, 246)
    nose.lineTo(263, 246)
    nose.lineTo(256, 254)
    nose.closeSubpath()
    p.drawPath(nose)

    mouth_pen = QPen(QColor("#363A4F"), 5.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(mouth_pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    mouth = QPainterPath()
    mouth.moveTo(234, 261)
    mouth.quadTo(245, 275, 256, 260)
    mouth.quadTo(267, 275, 278, 261)
    p.drawPath(mouth)

    # Cute little whiskers
    wh_pen = QPen(QColor("#C6A0F6"), 4.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    p.setPen(wh_pen)
    p.drawLine(QPointF(110, 234), QPointF(140, 238))
    p.drawLine(QPointF(106, 254), QPointF(138, 252))
    p.drawLine(QPointF(402, 234), QPointF(372, 238))
    p.drawLine(QPointF(406, 254), QPointF(374, 252))

    # ------------------------------------------------------------------
    # 3. Glowing Mini Space-Station Performance Monitor in Front
    # ------------------------------------------------------------------
    mon_outer = QRectF(116, 298, 280, 146)
    mon_grad = QLinearGradient(116, 298, 396, 444)
    mon_grad.setColorAt(0.0, QColor("#252A44"))
    mon_grad.setColorAt(1.0, QColor("#181A2C"))

    # Monitor glow halo
    p.setPen(QPen(QColor(138, 173, 244, 70), 14))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(mon_outer, 24, 24)

    # Monitor bezel
    p.setPen(QPen(QColor("#8AADF4"), 6.5))
    p.setBrush(QBrush(mon_grad))
    p.drawRoundedRect(mon_outer, 24, 24)

    # Inner screen subtle grid
    scr = QRectF(134, 316, 244, 110)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#141624"))
    p.drawRoundedRect(scr, 14, 14)

    grid_pen = QPen(QColor(138, 173, 244, 42), 2.0)
    p.setPen(grid_pen)
    for gy in (344, 372, 400):
        p.drawLine(QPointF(140, gy), QPointF(372, gy))
    for gx in (180, 226, 272, 318):
        p.drawLine(QPointF(gx, 322), QPointF(gx, 420))

    # Mint-Teal (#8BD5CA) Heartbeat / Performance Pulse Line
    pulse_pts = [
        QPointF(146, 386),
        QPointF(184, 386),
        QPointF(202, 360),
        QPointF(220, 404),
        QPointF(242, 332),
        QPointF(264, 408),
        QPointF(286, 366),
        QPointF(304, 386),
        QPointF(362, 386),
    ]
    pulse_path = QPainterPath(pulse_pts[0])
    for pt in pulse_pts[1:]:
        pulse_path.lineTo(pt)

    # Soft neon underglow on waveform
    glow_pen = QPen(QColor(139, 213, 202, 95), 16.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(glow_pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(pulse_path)

    # Crisp waveform stroke
    wave_pen = QPen(QColor("#8BD5CA"), 7.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(wave_pen)
    p.drawPath(pulse_path)

    # Glowing pink endpoint dot on waveform
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(245, 194, 231, 110))
    p.drawEllipse(QPointF(362, 386), 13, 13)
    p.setBrush(QColor("#F5C2E7"))
    p.drawEllipse(QPointF(362, 386), 6.5, 6.5)

    # Little sakura-pink cat paws gripping the top edge of the monitor!
    paw_pen = QPen(QColor("#C6A0F6"), 5.5)
    for px in (152, 312):
        p.setPen(paw_pen)
        p.setBrush(QBrush(QColor("#FCE2F3")))
        p.drawRoundedRect(QRectF(px, 282, 48, 36), 18, 18)
        # Cute little toe bean creases
        p.setPen(QPen(QColor("#E38BB5"), 3.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(px + 17, 304), QPointF(px + 17, 314))
        p.drawLine(QPointF(px + 31, 304), QPointF(px + 31, 314))

    p.restore()

    # ------------------------------------------------------------------
    # 4. Glossy Mauve-to-Pink Squircle Border Rim
    # ------------------------------------------------------------------
    rim_grad = QLinearGradient(24, 24, 488, 488)
    rim_grad.setColorAt(0.0, QColor("#F5C2E7"))
    rim_grad.setColorAt(0.5, QColor("#C6A0F6"))
    rim_grad.setColorAt(1.0, QColor("#8AADF4"))
    p.setPen(QPen(QBrush(rim_grad), 11.0))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(badge_path)

    p.end()
    return img


def save_multi_ico(master_img: QImage, ico_path: Path, sizes: tuple[int, ...] = (256, 128, 64, 48, 32, 24, 16)) -> None:
    """Pack multiple high-DPI RGBA PNG frames into a standard Windows .ico file."""
    png_blobs: list[tuple[int, bytes]] = []
    for sz in sizes:
        scaled = master_img.scaled(
            sz, sz,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        buf = QBuffer()
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        scaled.save(buf, "PNG")
        png_blobs.append((sz, bytes(buf.data())))

    count = len(png_blobs)
    header = struct.pack("<HHH", 0, 1, count)
    offset = 6 + 16 * count
    entries = bytearray()
    payload = bytearray()

    for sz, blob in png_blobs:
        w_byte = 0 if sz >= 256 else sz
        h_byte = 0 if sz >= 256 else sz
        entries += struct.pack("<BBBBHHII", w_byte, h_byte, 0, 0, 1, 32, len(blob), offset)
        payload += blob
        offset += len(blob)

    ico_path.parent.mkdir(parents=True, exist_ok=True)
    ico_path.write_bytes(header + entries + payload)


def main() -> None:
    app = QApplication([])
    assets_dir = Path(__file__).resolve().parent
    master = render_kitty_icon(512)
    png_path = assets_dir / "perflite_cat.png"
    ico_path = assets_dir / "perflite_cat.ico"
    master.save(str(png_path), "PNG")
    save_multi_ico(master, ico_path)
    print("Saved PNG:", png_path)
    print("Saved ICO:", ico_path, f"({ico_path.stat().st_size} bytes)")
    app.quit()


if __name__ == "__main__":
    main()
