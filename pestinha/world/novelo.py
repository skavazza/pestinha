"""
NOVELO - o novelo de lã: rola como a bolinha e vai deixando um fio pelo chão.

O novelo é uma bolinha (body/bolinha.py) com outro desenho: você pode pegar, arrastar e jogar. O fio é uma
janela à parte que não recebe cliques.
"""

import math

from PySide6.QtCore import QPointF, QRect, Qt
from PySide6.QtGui import QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from ..ajustes import RAIO_BOLINHA as RAIO
from ..body.bolinha import Ball
from ..body.desenho_la import LA, LA_ESCURA
from ..body.pet import overlay_flags, set_no_activate

PASSO_DO_FIO = 8                # px andados a cada ponto novo do fio
PONTOS_DO_FIO = 150             # o fio mais velho some
MARGEM = 6


class Novelo(Ball):
    """O novelo de lã."""

    def __init__(self):
        """Nasce fora da tela, até alguém pedir."""
        super().__init__(0, 0, kind="novelo")

    def paintEvent(self, _event):
        """Uma bola com voltas de lã que giram enquanto ela rola."""
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(self.width() / 2, self.height() / 2)
        p.rotate(math.degrees(self.angle))
        p.setPen(QPen(LA_ESCURA, 1.5))
        p.setBrush(LA)
        p.drawEllipse(QPointF(0, 0), RAIO, RAIO)
        p.setBrush(Qt.NoBrush)
        for giro in (0, 60, 120):
            p.save()
            p.rotate(giro)
            for achatado, tom in ((0.30, LA_ESCURA), (0.62, LA.lighter(125))):
                p.setPen(QPen(tom, 1.6))
                p.drawEllipse(QPointF(0, 0), RAIO * 0.93, RAIO * achatado)
            p.restore()
        p.end()


class Fio(QWidget):
    """O fio que o novelo solta. Cada ponto cai até o chão e fica."""

    def __init__(self):
        """Janela transparente, atravessada pelos cliques."""
        super().__init__(None, overlay_flags() | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.pontos = []                # [x, y, velocidade de queda, chão deste ponto]
        self._soltos = 0

    def showEvent(self, event):
        """Ao aparecer, não rouba o foco do programa que você está usando."""
        super().showEvent(event)
        set_no_activate(self)

    def recolher(self):
        """Some com o fio inteiro."""
        self.pontos = []
        self.hide()

    def tick(self, dt, x, y, chao):
        """Solta fio de onde o novelo está e deixa cair o que está no ar."""
        mexeu = False
        if not self.pontos or math.hypot(x - self.pontos[-1][0], y - self.pontos[-1][1]) >= PASSO_DO_FIO:
            self._soltos += 1
            ondulado = 3.0 * math.sin(self._soltos * 0.9)       # no chão, o fio não fica uma régua
            self.pontos = [*self.pontos, [x, y, 0.0, chao - 5 + ondulado]][-PONTOS_DO_FIO:]
            mexeu = True
        for ponto in self.pontos:
            if ponto[1] < ponto[3]:
                ponto[2] += 900.0 * dt
                ponto[1] = min(ponto[3], ponto[1] + ponto[2] * dt)
                mexeu = True
        if not mexeu:
            return
        xs, ys = [p[0] for p in self.pontos], [p[1] for p in self.pontos]
        esquerda, topo = math.floor(min(xs)) - MARGEM, math.floor(min(ys)) - MARGEM
        self.setGeometry(QRect(esquerda, topo, math.ceil(max(xs)) + MARGEM - esquerda, math.ceil(max(ys)) + MARGEM - topo))
        self.update()

    def paintEvent(self, _event):
        """O fio, passando suave por todos os pontos."""
        if len(self.pontos) < 2:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(-self.x(), -self.y())
        caminho = QPainterPath(QPointF(*self.pontos[0][:2]))
        for atual, depois in zip(self.pontos[1:], self.pontos[2:]):
            caminho.quadTo(QPointF(*atual[:2]), QPointF((atual[0] + depois[0]) / 2, (atual[1] + depois[1]) / 2))
        caminho.lineTo(QPointF(*self.pontos[-1][:2]))
        p.setPen(QPen(LA, 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPath(caminho)
        p.end()
