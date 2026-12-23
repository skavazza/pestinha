"""
POLTRONA - a poltrona em que o pet senta para descansar, tomar café, observar e refletir: só o desenho.

Ela fica atrás dele. "Sentar" é só ilusão: o corpo continua no chão e o desenho sobe (ver PetState.desvio).
"""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget

from ..body.pet import overlay_flags, set_no_activate

POLTRONA_W, POLTRONA_H = 214, 142
ASSENTO = 30                    # px do chão ao assento: quanto ele sobe
ESTOFADO, CLARO, ESCURO, MADEIRA = QColor("#b4574a"), QColor("#c96d5e"), QColor("#7a352d"), QColor("#6b4a2f")


class Poltrona(QWidget):
    """A poltrona, apoiada no chão. Os cliques passam por ela."""

    def __init__(self):
        """Nasce escondida."""
        super().__init__(None, overlay_flags() | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(POLTRONA_W, POLTRONA_H)

    def showEvent(self, event):
        """Ao aparecer, não rouba o foco do programa que você está usando."""
        super().showEvent(event)
        set_no_activate(self)

    def por(self, x, chao):
        """Põe a poltrona no chão, com o meio em x."""
        self.move(round(x - POLTRONA_W / 2), round(chao - POLTRONA_H))

    def paintEvent(self, _event):
        """Pés, encosto, assento e os dois braços."""
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = POLTRONA_W, POLTRONA_H
        p.setPen(QPen(ESCURO, 2))
        p.setBrush(MADEIRA)
        for x in (24, w - 36):
            p.drawRoundedRect(QRectF(x, h - 13, 12, 12), 3, 3)
        p.setBrush(ESTOFADO)
        p.drawRoundedRect(QRectF(22, 2, w - 44, h - 30), 30, 30)             # encosto
        p.setPen(QPen(ESCURO, 1.2))
        p.setBrush(CLARO)
        for x in (w / 2 - 36, w / 2, w / 2 + 36):                            # botões do estofado
            p.drawEllipse(QRectF(x - 3, 20, 6, 6))
        p.setPen(QPen(ESCURO, 2))
        p.drawRoundedRect(QRectF(26, h - ASSENTO - 4, w - 52, 24), 8, 8)     # assento
        p.setBrush(ESTOFADO)
        for x in (3, w - 33):
            p.drawRoundedRect(QRectF(x, h - 74, 30, 64), 13, 13)             # braços
        p.end()
