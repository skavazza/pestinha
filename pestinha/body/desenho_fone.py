"""
DESENHO DO FONE - o fone de ouvido de quando toca música e as notinhas que sobem.

O fone é uma camada por cima do corpo, nas medidas da cabeça de cada um: acompanha giro, nado e balanço.
"""

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen

from ..ajustes import NOTINHA_CADA_S, NOTINHA_DURA_S

ARCO, CONTORNO, ALMOFADA = QColor("#f4f5f7"), QColor("#23262e"), QColor("#ff7a59")
ANIMADO = 0.4                   # gosto pela música a partir do qual as notinhas dobram
# por corpo: meia largura da cabeça, topo e ombro do arco, altura das conchas e tamanho delas
MEDIDAS = {"telinha": (61, -53, -58, 0, (15, 36)), "polvo": (38, -47, -34, -9, (11, 26))}


def desenhar_fone(p, corpo, posto):
    """Fone na cabeça, com centro na origem. `posto` vai de 0 a 1: ele desce e aparece ao ser colocado."""
    if posto <= 0:
        return
    meia, topo, ombro, meio, (largura, altura) = MEDIDAS[corpo]
    p.save()
    p.setOpacity(p.opacity() * min(1.0, posto * 1.5))
    p.translate(0, -26 * (1 - posto))
    arco = QPainterPath(QPointF(-meia, meio))
    arco.cubicTo(-meia, ombro, -meia * 0.62, topo, 0, topo)
    arco.cubicTo(meia * 0.62, topo, meia, ombro, meia, meio)
    p.setBrush(Qt.NoBrush)
    for cor, grossura in ((CONTORNO, 8.5), (ARCO, 5)):
        p.setPen(QPen(cor, grossura, Qt.SolidLine, Qt.RoundCap))
        p.drawPath(arco)
    for lado in (-1, 1):
        p.setPen(QPen(CONTORNO, 1.8))
        p.setBrush(ALMOFADA)
        p.drawRoundedRect(QRectF(lado * (meia - 4) - largura / 2, meio - altura / 2, largura, altura), 6, 6)
        p.setBrush(ARCO)
        p.drawRoundedRect(QRectF(lado * (meia + 3) - largura * 0.32, meio - altura * 0.36, largura * 0.64, altura * 0.72), 4, 4)
    p.restore()


def desenhar_notinhas(p, x, y, embalo, now, animado=False):
    """Uma notinha de vez em quando, subindo ao lado da cabeça e sumindo. `animado` dobra a quantidade."""
    volta, t = divmod(now, NOTINHA_CADA_S / 2)
    meio, volta = volta % 2, volta // 2
    if meio and not animado:
        return
    t /= NOTINHA_DURA_S
    if embalo <= 0 or t >= 1:
        return
    lado = 1 if int(volta + meio) % 2 else -1
    p.save()
    p.setOpacity(p.opacity() * embalo * min(1.0, t * 6) * min(1.0, (1 - t) * 2.5))
    p.translate(x + lado * (30 + 14 * t + 4 * math.sin(t * math.tau)), y - 26 * t)
    p.rotate(8 * math.sin(t * math.tau))
    nota = QPainterPath()
    nota.setFillRule(Qt.WindingFill)
    dupla = int(volta) % 3 == 0
    for dx in ((-5, 5) if dupla else (0,)):
        nota.addEllipse(QPointF(dx - 2.5, 5), 3.6, 2.8)
        nota.addRect(QRectF(dx - 0.6, -9, 1.9, 14))
    if dupla:
        nota.addRect(QRectF(-5.6, -11, 11.9, 3.6))
    else:
        nota.addPolygon([QPointF(0.4, -9), QPointF(7, -4), QPointF(6, 0), QPointF(0.4, -4)])
    nota = nota.simplified()
    p.setPen(QPen(ARCO, 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    p.drawPath(nota)                        # borda clara: aparece em fundo escuro também
    p.setPen(Qt.NoPen)
    p.setBrush(CONTORNO)
    p.drawPath(nota)
    p.restore()
