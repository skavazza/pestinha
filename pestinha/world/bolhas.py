"""
BOLHAS - bolhas de sabão que sobem balançando e estouram quando o pet ou o cursor encosta.

Cada bolha é uma janelinha que não recebe cliques: ela nunca atrapalha o programa que está embaixo.
"""

import math
import random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap, QRadialGradient
from PySide6.QtWidgets import QWidget

from ..body.pet import overlay_flags, set_no_activate

ESTOURO_S = 0.18
RAIOS = (13, 28)                # px, menor e maior
SOBE = (28.0, 62.0)             # px/s
VIDA_S = (9.0, 15.0)
FOLGA = 8                       # px em volta da bolha, para as gotas do estouro
CORES = ("#7fd4ff", "#ff9bd2", "#a8ff9b", "#ffe08a", "#c3a6ff")


def _desenho(raio, densidade):
    """A bolha pronta: pele fina com reflexo de arco-íris. Desenhada uma vez só; depois a janela apenas anda."""
    lado = (raio + FOLGA) * 2
    imagem = QPixmap(round(lado * densidade), round(lado * densidade))
    imagem.setDevicePixelRatio(densidade)
    imagem.fill(Qt.transparent)
    p = QPainter(imagem)
    p.setRenderHint(QPainter.Antialiasing)
    c = QPointF(lado / 2, lado / 2)
    cor, outra = (QColor(x) for x in random.sample(CORES, 2))
    pele = QRadialGradient(c, raio)
    for onde, tom, alfa in ((0.0, cor, 18), (0.7, cor, 45), (0.92, outra, 130), (1.0, cor, 190)):
        pele.setColorAt(onde, QColor(tom.red(), tom.green(), tom.blue(), alfa))
    p.setPen(QPen(QColor(255, 255, 255, 170), 1.2))
    p.setBrush(pele)
    p.drawEllipse(c, raio - 1, raio - 1)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(255, 255, 255, 210))
    p.drawEllipse(c + QPointF(-raio * 0.38, -raio * 0.42), raio * 0.20, raio * 0.13)
    p.drawEllipse(c + QPointF(raio * 0.42, raio * 0.40), raio * 0.08, raio * 0.08)
    p.end()
    return imagem


class Bolha(QWidget):
    """Uma bolha: sobe, balança e some ao estourar."""

    def __init__(self, x, y, teto, raios=RAIOS, vida=VIDA_S):
        """Nasce em (x, y); acima de `teto` ela estoura sozinha. `raios` e `vida`: menor e maior."""
        super().__init__(None, overlay_flags() | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.raio = random.randint(*raios)
        self.setFixedSize((self.raio + FOLGA) * 2, (self.raio + FOLGA) * 2)
        self.x0, self.y0, self.teto = x, y, teto
        self.sobe, self.deriva = random.uniform(*SOBE), random.uniform(-26.0, 26.0)
        self.balanco, self.ritmo = random.uniform(6.0, 18.0), random.uniform(1.2, 2.2)
        self.vida = random.uniform(*vida)
        self.idade = 0.0
        self.estourou = None            # idade em que estourou, ou None
        self.imagem = _desenho(self.raio, self.devicePixelRatioF())
        self._andar()

    def showEvent(self, event):
        """Ao aparecer, não rouba o foco do programa que você está usando."""
        super().showEvent(event)
        set_no_activate(self)

    @property
    def centro(self):
        """Onde ela está agora, em (x, y) da tela."""
        return (self.x0 + self.deriva * self.idade + self.balanco * math.sin(self.idade * self.ritmo),
                self.y0 - self.sobe * self.idade)

    def _andar(self):
        """Leva a janela para o lugar da bolha."""
        x, y = self.centro
        self.move(round(x - self.width() / 2), round(y - self.height() / 2))

    def tick(self, dt):
        """Um quadro. Devolve False quando ela já pode ser descartada."""
        if self.estourou is None:
            self.idade += dt
            self._andar()
            if self.idade >= self.vida or self.centro[1] - self.raio <= self.teto:
                self.estourar()
            return True
        self.estourou += dt
        self.update()
        return self.estourou < ESTOURO_S

    def encosta(self, x, y, alcance):
        """O ponto está a menos de `alcance` da pele da bolha?"""
        cx, cy = self.centro
        return self.estourou is None and math.hypot(cx - x, cy - y) < self.raio + alcance

    def estourar(self):
        """Vira um anel de gotinhas por um instante."""
        if self.estourou is None:
            self.estourou = 0.0
            self.update()

    def paintEvent(self, _event):
        """A bolha inteira, ou as gotas do estouro."""
        p = QPainter(self)
        if self.estourou is None:
            p.drawPixmap(0, 0, self.imagem)
            p.end()
            return
        p.setRenderHint(QPainter.Antialiasing)
        parte = min(1.0, self.estourou / ESTOURO_S)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(200, 235, 255, round(220 * (1 - parte))))
        c, r = QPointF(self.width() / 2, self.height() / 2), self.raio * (0.8 + 0.4 * parte)
        for k in range(9):
            a = k * math.tau / 9
            p.drawEllipse(QRectF(c.x() + math.cos(a) * r - 2, c.y() + math.sin(a) * r - 2, 4, 4))
        p.end()
