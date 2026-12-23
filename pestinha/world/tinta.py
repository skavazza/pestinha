"""
TINTA - a nuvem que o polvo solta quando leva um susto: cresce, clareia e some em poucos segundos.

É uma janela que não recebe cliques: dá para continuar usando o que está embaixo.
"""

import math
import random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPixmap, QRadialGradient
from PySide6.QtWidgets import QWidget

from ..body.pet import overlay_flags, set_no_activate

VIDA_S = 3.2
LADO = 260                      # px
MANCHAS = 13
FORCA = 0.62                    # opacidade de cada mancha no começo


def _mancha(cor):
    """Uma mancha redonda de borda macia, desenhada uma vez só."""
    imagem = QPixmap(96, 96)
    imagem.fill(Qt.transparent)
    tom = QRadialGradient(QPointF(48, 48), 48)
    for onde, alfa in ((0.0, 255), (0.55, 215), (0.8, 90), (1.0, 0)):
        tom.setColorAt(onde, QColor(cor.red(), cor.green(), cor.blue(), alfa))
    p = QPainter(imagem)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(tom)
    p.drawEllipse(0, 0, 96, 96)
    p.end()
    return imagem


class NuvemDeTinta(QWidget):
    """Várias manchas que se espalham do centro para fora."""

    def __init__(self, x, y, cor):
        """Nasce em volta de (x, y)."""
        super().__init__(None, overlay_flags() | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(LADO, LADO)
        self.move(round(x - LADO / 2), round(y - LADO / 2))
        self.idade = 0.0
        self.imagem = _mancha(cor)
        self.manchas = [(random.uniform(0, math.tau), random.uniform(0.15, 1.0), random.uniform(20, 38))
                        for _ in range(MANCHAS)]        # direção, até onde vai, raio

    def showEvent(self, event):
        """Ao aparecer, não rouba o foco."""
        super().showEvent(event)
        set_no_activate(self)

    def tick(self, dt):
        """Um quadro. Devolve False quando já sumiu."""
        self.idade += dt
        self.update()
        return self.idade < VIDA_S

    def paintEvent(self, _event):
        """Espalha depressa no começo e clareia no fim."""
        parte = min(1.0, self.idade / VIDA_S)
        abre = 1.0 - math.exp(-5.0 * parte)
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setOpacity(FORCA * min(1.0, 1.7 * (1.0 - parte)))
        for angulo, longe, raio in self.manchas:
            r = raio * (0.6 + 0.8 * abre)
            alcance = longe * (LADO / 2 - 56) * abre
            x = LADO / 2 + math.cos(angulo) * alcance
            y = LADO / 2 + math.sin(angulo) * alcance * 0.75 - 10 * parte
            p.drawPixmap(QRectF(x - r, y - r, 2 * r, 2 * r), self.imagem, QRectF(self.imagem.rect()))
        p.end()
