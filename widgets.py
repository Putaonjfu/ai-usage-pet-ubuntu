"""Native Qt frosted obsidian glass surface, minimalist gauge, and compositor-aware dragging."""
from __future__ import annotations

import math
from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QStyle,
    QStyleOptionComboBox,
    QStylePainter,
    QWidget,
)


def status_palette(remaining: float | None) -> tuple[QColor, QColor, QColor]:
    """Return (start_color, end_color, glow_color) for the current quota level."""
    if remaining is None:
        return QColor('#818CF8'), QColor('#38BDF8'), QColor(129, 140, 248, 34)
    if remaining <= 10:
        return QColor('#FB7185'), QColor('#EF4444'), QColor(244, 63, 94, 46)
    if remaining <= 25:
        return QColor('#FBBF24'), QColor('#F97316'), QColor(251, 191, 36, 40)
    return QColor('#34D399'), QColor('#38BDF8'), QColor(56, 189, 248, 36)


class GlassSurface(QWidget):
    """Dark obsidian frosted-glass Dynamic Island container with crisp specular rim."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._accent = QColor(56, 189, 248, 28)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    def set_accent(self, color: QColor):
        if color != self._accent:
            self._accent = color
            self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        radius = 20.0

        path = QPainterPath()
        path.addRoundedRect(rect, radius, radius)

        # Deep obsidian glass body
        body = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        body.setColorAt(0.0, QColor(27, 30, 40, 242))
        body.setColorAt(0.55, QColor(18, 20, 28, 246))
        body.setColorAt(1.0, QColor(13, 15, 22, 250))
        p.fillPath(path, body)

        # Soft ambient glow behind the left gauge region
        p.save()
        p.setClipPath(path)
        glow_center = QPointF(rect.left() + 42.0, rect.top() + 40.0)
        glow = QRadialGradient(glow_center, 74.0)
        c = QColor(self._accent)
        glow.setColorAt(0.0, QColor(c.red(), c.green(), c.blue(), 34))
        glow.setColorAt(0.65, QColor(c.red(), c.green(), c.blue(), 10))
        glow.setColorAt(1.0, QColor(c.red(), c.green(), c.blue(), 0))
        p.fillRect(rect, glow)

        # Subtle top frosted highlight sheen
        sheen = QLinearGradient(rect.topLeft(), QPointF(rect.left(), rect.top() + 26.0))
        sheen.setColorAt(0.0, QColor(255, 255, 255, 16))
        sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.fillRect(QRectF(rect.left(), rect.top(), rect.width(), 26.0), sheen)
        p.restore()

        # Crisp outer dark hairline for contrast on light desktops
        p.setPen(QPen(QColor(0, 0, 0, 145), 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(rect, radius, radius)

        # Inner specular glass rim (brighter along top edge)
        inner = rect.adjusted(1.0, 1.0, -1.0, -1.0)
        rim = QLinearGradient(inner.topLeft(), inner.bottomLeft())
        rim.setColorAt(0.0, QColor(255, 255, 255, 42))
        rim.setColorAt(0.35, QColor(255, 255, 255, 16))
        rim.setColorAt(1.0, QColor(255, 255, 255, 9))
        p.setPen(QPen(rim, 1.0))
        p.drawRoundedRect(inner, radius - 1.0, radius - 1.0)
        p.end()


class ProviderSelector(QComboBox):
    """Keep the closed control readable, and ignore accidental wheel switching."""

    def paintEvent(self, event):
        option = QStyleOptionComboBox()
        self.initStyleOption(option)
        option.state &= ~QStyle.StateFlag.State_HasFocus
        field = self.style().subControlRect(
            QStyle.ComplexControl.CC_ComboBox,
            option,
            QStyle.SubControl.SC_ComboBoxEditField,
            self,
        )
        if option.fontMetrics.horizontalAdvance(option.currentText) > field.width():
            # Full plan names stay in the menu and tooltip, instead of clipping.
            option.currentText = (
                'Codex'
                if self.currentData() == 'codex'
                else option.fontMetrics.elidedText(
                    option.currentText, Qt.TextElideMode.ElideRight, field.width()
                )
            )
        painter = QStylePainter(self)
        painter.drawComplexControl(QStyle.ComplexControl.CC_ComboBox, option)
        painter.drawControl(QStyle.ControlElement.CE_ComboBoxLabel, option)

    def wheelEvent(self, event):
        if self.view().isVisible():
            super().wheelEvent(event)
        else:
            event.ignore()


class WindowDrag(QObject):
    """Let Wayland/X11 own the gesture; use manual movement only off Wayland."""

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.offset = None
        self.native = False

    def attach(self, widget):
        widget.installEventFilter(self)
        widget.setCursor(Qt.CursorShape.OpenHandCursor)

    def eventFilter(self, watched, event):
        kind = event.type()
        if kind == QEvent.Type.MouseButtonDblClick and event.button() == Qt.MouseButton.LeftButton:
            self.window.toggle()
            return True
        if kind == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
            self.offset = event.globalPosition().toPoint() - self.window.frameGeometry().topLeft()
            handle = self.window.windowHandle()
            # Must run during the press event: Wayland needs its input serial.
            self.native = bool(handle and handle.startSystemMove())
            return True
        if kind == QEvent.Type.MouseMove and event.buttons() & Qt.MouseButton.LeftButton:
            if self.offset is not None and not self.native and not QApplication.platformName().startswith('wayland'):
                self.window.move(event.globalPosition().toPoint() - self.offset)
            return self.offset is not None
        if kind == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton:
            self.offset = None
            self.native = False
            return True
        return super().eventFilter(watched, event)


class PetScene(QWidget):
    """Minimalist dark-glass circular progress gauge with status gradient and subtle glow."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(56)
        self.tick = 0
        self.busy = False
        self.remaining: float | None = None
        self.provider: str = 'codex'
        self.has_value: bool = False
        self.setToolTip('按住拖动 · 双击展开 / 收起')
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.animate)
        self.timer.start(80)

    def animate(self):
        if self.busy:
            self.tick += 1
            self.update()
        else:
            # Gentle low-frequency pulse only every few ticks when idle
            self.tick += 1
            if self.tick % 4 == 0:
                self.update()

    def _draw_center_glyph(self, p: QPainter, start_c: QColor, end_c: QColor):
        grad = QLinearGradient(QPointF(30, 30), QPointF(58, 58))
        grad.setColorAt(0.0, start_c)
        grad.setColorAt(1.0, end_c)

        if self.provider in ('deepseek', 'openai') and self.remaining is None:
            symbol = '¥' if self.provider == 'deepseek' else '$'
            font = p.font()
            font.setPointSizeF(17.5)
            font.setBold(True)
            p.setFont(font)
            p.setPen(QPen(start_c.lighter(120) if self.has_value else QColor(148, 163, 184, 150)))
            p.drawText(QRectF(20, 20, 48, 48), Qt.AlignmentFlag.AlignCenter, symbol)
            return

        # Minimal 4-point AI spark glyph
        cx, cy = 44.0, 44.0
        pulse = 1.0 + 0.04 * math.sin(self.tick * 0.14)
        outer_r = 12.5 * pulse
        inner_r = 3.2 * pulse
        spark = QPainterPath()
        spark.moveTo(cx, cy - outer_r)
        spark.quadTo(cx + inner_r * 0.45, cy - inner_r * 0.45, cx + outer_r, cy)
        spark.quadTo(cx + inner_r * 0.45, cy + inner_r * 0.45, cx, cy + outer_r)
        spark.quadTo(cx - inner_r * 0.45, cy + inner_r * 0.45, cx - outer_r, cy)
        spark.quadTo(cx - inner_r * 0.45, cy - inner_r * 0.45, cx, cy - outer_r)
        spark.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(grad)
        p.drawPath(spark)

        # Crisp white core pinpoint
        p.setBrush(QColor(255, 255, 255, 210))
        p.drawEllipse(QPointF(cx, cy), 1.7, 1.7)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        side = min(self.width(), self.height())
        p.translate((self.width() - side) / 2.0, (self.height() - side) / 2.0)
        p.scale(side / 88.0, side / 88.0)

        start_c, end_c, glow_c = status_palette(self.remaining)
        ring = QRectF(8.0, 8.0, 72.0, 72.0)

        # Ambient radial glow inside gauge
        halo = QRadialGradient(QPointF(44.0, 44.0), 42.0)
        halo.setColorAt(0.0, QColor(glow_c.red(), glow_c.green(), glow_c.blue(), 46))
        halo.setColorAt(0.68, QColor(glow_c.red(), glow_c.green(), glow_c.blue(), 14))
        halo.setColorAt(1.0, QColor(glow_c.red(), glow_c.green(), glow_c.blue(), 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(halo)
        p.drawEllipse(QRectF(2.0, 2.0, 84.0, 84.0))

        # Recessed dark frosted inner dial
        dial = QRectF(14.5, 14.5, 59.0, 59.0)
        dial_grad = QLinearGradient(dial.topLeft(), dial.bottomLeft())
        dial_grad.setColorAt(0.0, QColor(255, 255, 255, 13))
        dial_grad.setColorAt(1.0, QColor(255, 255, 255, 4))
        p.setBrush(dial_grad)
        p.setPen(QPen(QColor(255, 255, 255, 18), 1.0))
        p.drawEllipse(dial)

        # Base circular track
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 24), 6.2))
        p.drawEllipse(ring)

        # Active progress arc or ambient balance ring
        arc_grad = QLinearGradient(ring.topLeft(), ring.bottomRight())
        arc_grad.setColorAt(0.0, start_c)
        arc_grad.setColorAt(1.0, end_c)

        if self.remaining is not None:
            pct = max(0.0, min(100.0, float(self.remaining)))
            span_deg = -(pct / 100.0) * 360.0
            if pct > 0:
                # Subtle glow stroke underneath
                glow_pen = QPen(QColor(start_c.red(), start_c.green(), start_c.blue(), 58), 10.5,
                                Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
                p.setPen(glow_pen)
                p.drawArc(ring, 90 * 16, round(span_deg * 16))

                # Crisp main progress stroke
                p.setPen(QPen(arc_grad, 6.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawArc(ring, 90 * 16, round(span_deg * 16))

                # Glowing leading tip indicator
                end_rad = math.radians(90.0 + span_deg)
                tip_x = 44.0 + 36.0 * math.cos(end_rad)
                tip_y = 44.0 - 36.0 * math.sin(end_rad)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(255, 255, 255, 220))
                p.drawEllipse(QPointF(tip_x, tip_y), 2.1, 2.1)
        elif self.has_value:
            # Clean full gradient ring when displaying monetary balance (DeepSeek / OpenAI API)
            glow_pen = QPen(QColor(start_c.red(), start_c.green(), start_c.blue(), 42), 9.0)
            p.setPen(glow_pen)
            p.drawEllipse(ring)
            p.setPen(QPen(arc_grad, 5.0))
            p.drawEllipse(ring)

        # Busy orbiting comet indicator
        if self.busy:
            p.setPen(QPen(QColor('#7DD3FC'), 4.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawArc(ring, -(self.tick * 16) * 16, 72 * 16)

        # Minimal center glyph
        self._draw_center_glyph(p, start_c, end_c)
        p.end()
