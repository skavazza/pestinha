"""
DESENHO DOS DESEJOS - o tema de cada desejo na nuvem de pensamento, e o café e o biscoito que ele segura.
"""

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen

TINTA, MASSA, GOTA, LOUCA, CAFE = (QColor(c) for c in ("#2a2740", "#d9a05b", "#5b3a22", "#f7f4ee", "#6b4226"))
MAO = {"telinha": (50, 29), "polvo": (42, 18)}      # onde ele segura o lanche, a partir do centro do corpo
GOLE_S = 7.0
MORDIDAS = 4


def _caneta(p, cor=TINTA, grossura=1.4):
    p.setPen(QPen(cor, grossura, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))


def _xicara(p, cheia=1.0):
    """Uma xícara com a boca em cima da origem."""
    _caneta(p)
    p.setBrush(Qt.NoBrush)
    p.drawEllipse(QRectF(5, -3, 7, 7))
    p.setBrush(LOUCA)
    p.drawRoundedRect(QRectF(-7, -6, 14, 13), 3, 3)
    p.setBrush(CAFE if cheia > 0 else LOUCA)
    p.drawEllipse(QRectF(-7, -8, 14, 4.5))


def _biscoito(p, comido=0.0):
    """Um biscoito com gotas de chocolate, já sem as mordidas que ele deu."""
    forma = QPainterPath()
    forma.addEllipse(QPointF(0, 0), 8.5, 8.5)
    for i in range(int(comido * MORDIDAS + 0.001)):
        mordida = QPainterPath()
        mordida.addEllipse(QPointF(-8 + i * 5, -6 + (i % 2) * 7), 5.5, 6.5)
        forma = forma.subtracted(mordida)
    _caneta(p, GOTA)
    p.setBrush(MASSA)
    p.drawPath(forma)
    p.setPen(Qt.NoPen)
    p.setBrush(GOTA)
    for x, y in ((4, -3), (3, 4), (-3, 3), (-3, -3)):
        if forma.contains(QPointF(x, y)):
            p.drawEllipse(QPointF(x, y), 1.4, 1.4)


def _poltrona(p):
    _caneta(p)
    p.setBrush(QColor("#b4574a"))
    p.drawRoundedRect(QRectF(-7, -9, 14, 13), 4, 4)
    p.drawRoundedRect(QRectF(-10, -2, 5, 9), 2, 2)
    p.drawRoundedRect(QRectF(5, -2, 5, 9), 2, 2)
    p.drawRoundedRect(QRectF(-6, 1, 12, 5), 2, 2)


def _tela(p):
    _caneta(p)
    p.setBrush(QColor("#9fd3f0"))
    p.drawRoundedRect(QRectF(-9, -8, 18, 12), 2, 2)
    p.drawLine(QPointF(0, 4), QPointF(0, 7))
    p.drawLine(QPointF(-4, 7), QPointF(4, 7))


def _reticencias(p):
    p.setPen(Qt.NoPen)
    p.setBrush(TINTA)
    for x in (-7, 0, 7):
        p.drawEllipse(QPointF(x, 0), 2.1, 2.1)


def _bolhas(p):
    _caneta(p, QColor("#4a9bd1"))
    p.setBrush(QColor(159, 211, 240, 110))
    for x, y, r in ((-5, 2, 5), (5, -3, 4), (4, 6, 2.5)):
        p.drawEllipse(QPointF(x, y), r, r)


def _novelo(p):
    _caneta(p, QColor("#8c2f57"))
    p.setBrush(QColor("#e0609a"))
    p.drawEllipse(QPointF(0, 0), 7.5, 7.5)
    p.setBrush(Qt.NoBrush)
    p.drawArc(QRectF(-12, -6, 16, 14), -50 * 16, 100 * 16)
    p.drawArc(QRectF(-5, -12, 14, 16), 200 * 16, 110 * 16)
    p.drawLine(QPointF(5, 6), QPointF(11, 7))


def _caixa(p):
    _caneta(p, QColor("#8d6636"))
    p.setBrush(QColor("#c99a5b"))
    p.drawRect(QRectF(-8, -3, 16, 10))
    p.drawLine(QPointF(-8, -3), QPointF(-12, -7))
    p.drawLine(QPointF(8, -3), QPointF(12, -7))


def _espiando(p):
    _caneta(p)
    p.setBrush(QColor("#8a93a6"))
    p.drawRect(QRectF(-10, 0, 20, 7))
    p.setBrush(TINTA)
    for x in (-3.5, 3.5):
        p.drawEllipse(QPointF(x, -4), 1.8, 2.6)


def _cursor(p):
    _caneta(p)
    p.setBrush(QColor("#ffffff"))
    seta = QPainterPath(QPointF(-5, -9))
    for x, y in ((-5, 6), (-1, 3), (2, 8), (5, 7), (2, 2), (7, 2)):
        seta.lineTo(x, y)
    seta.closeSubpath()
    p.drawPath(seta)


def _ondas(p):
    _caneta(p, QColor("#2f86c0"), 2)
    p.setBrush(Qt.NoBrush)
    for y in (-3, 4):
        onda = QPainterPath(QPointF(-10, y))
        onda.cubicTo(-6, y - 6, -4, y + 6, 0, y)
        onda.cubicTo(4, y - 6, 6, y + 6, 10, y)
        p.drawPath(onda)


def _nota(p):
    _caneta(p, TINTA, 1.8)
    p.setBrush(TINTA)
    p.drawEllipse(QPointF(-4, 5), 3, 2.3)
    p.drawEllipse(QPointF(5, 3), 3, 2.3)
    p.drawLine(QPointF(-1.4, 5), QPointF(-1.4, -7))
    p.drawLine(QPointF(7.6, 3), QPointF(7.6, -9))
    p.drawLine(QPointF(-1.4, -7), QPointF(7.6, -9))


# os que faltam (carinho e bolinha) usam os temas dos sonhos, em desenho_rosto.py
TEMAS = {"poltrona": _poltrona, "cafe": _xicara, "biscoito": _biscoito, "observar": _tela, "refletir": _reticencias,
         "bolhas": _bolhas, "novelo": _novelo, "caixa": _caixa, "esconde": _espiando, "pega": _cursor, "nadar": _ondas,
         "musica": _nota}


def desenhar_lanche(p, corpo, lanche, now):
    """O café (com fumaça e goles) ou o biscoito (com mordidas), com o centro do corpo na origem."""
    if lanche is None:
        return
    tipo, passou = lanche
    x, y = MAO[corpo]
    p.save()
    if tipo == "cafe":
        gole = max(0.0, math.sin(now * math.tau / GOLE_S) - 0.6) / 0.4        # leva à boca de vez em quando
        p.translate(x - gole * x * 0.6, y - gole * 6)
        p.rotate(-28 * gole)
        p.scale(1.5, 1.5)
        _xicara(p, 1 - passou)
        if gole == 0 and passou < 0.7:
            _caneta(p, QColor(255, 255, 255, 190), 1.3)
            p.setBrush(Qt.NoBrush)
            for dx in (-3, 3):
                onda = 1.6 * math.sin(now * 2.2 + dx)
                fumaca = QPainterPath(QPointF(dx, -11))
                fumaca.cubicTo(dx + onda, -14, dx - onda, -17, dx + onda, -20)
                p.drawPath(fumaca)
    elif passou < 1:
        p.translate(x * 0.7, y + 1.5 * math.sin(now * 9))
        p.scale(1.4, 1.4)
        _biscoito(p, passou)
        if passou * MORDIDAS % 1 < 0.3 and passou > 0.2:                      # farelos logo depois da mordida
            p.setPen(Qt.NoPen)
            p.setBrush(MASSA)
            queda = passou * MORDIDAS % 1 * 40
            for dx in (-7, -2, 4):
                p.drawEllipse(QPointF(dx, 6 + queda * (1 + dx / 30)), 1.1, 1.1)
    p.restore()
