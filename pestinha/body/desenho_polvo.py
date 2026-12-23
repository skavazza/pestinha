"""
DESENHO DO POLVO - o corpo de polvo: cabeça redonda e seis tentáculos que balançam.

É a alternativa à telinha para o pet que pede `"corpo": "polvo"` em pets/<pet>.json. Cabe no mesmo
espaço dela (BODY_W x BODY_H), porque a física e o notebook contam com esse tamanho. Os olhos são os
mesmos de desenho_rosto.py. Aqui as cores da aparência viram: moldura = contorno, casca = pele,
tela = sombra, olho = olhos, brilho = reflexos.
"""

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QImage, QPainter, QPainterPath, QPen, QPolygonF

from .desenho_rosto import BODY_H, BODY_W, desenhar_acessorio_do_corpo, desenhar_feicoes

# emoção -> (altura dos tentáculos de cima: 0 caídos ... 1 erguidos, amplitude do balanço em px)
POSES = {
    "observando": (0.8, 1.5),
    "contente": (0.9, 2.0),
    "feliz": (1.0, 4.0),
    "curioso": (1.0, 2.0),
    "bravo": (1.0, 3.0),
    "triste": (0.0, 0.6),
    "assustado": (1.0, 1.0),
    "dramatico": (0.5, 2.0),
    "dormindo": (0.0, 0.5),
}
BALANCO = 2.6                   # rad/s
CONTORNO = 2.4                  # px em volta de cada tentáculo
CHAO = BODY_H / 2 - 4.5         # a ponta não desce mais que isso: com o contorno, encosta na borda do corpo
QUADROS_CORPO = 15              # por segundo: redesenhar os tentáculos a 60 custaria um quarto de um núcleo
MARGEM = 6                      # px em volta do corpo, na imagem guardada
ESCALA_OLHOS = 0.7              # os olhos foram feitos para a telinha, mais larga que a cabeça

# Lado direito, da base à ponta; o esquerdo é o espelho.
DE_CIMA_ERGUIDO = [(22, 12), (38, 15), (44, 0), (46, -17), (54, -17), (55, -9)]
DE_CIMA_CAIDO = [(22, 12), (36, 15), (43, 24), (47, 33), (51, 38), (55, 36)]
DE_FORA = [(16, 14), (27, 21), (31, 31), (38, 38), (45, 35)]
DE_DENTRO = [(7, 14), (11, 24), (9, 33), (15, 39), (22, 37)]


def _curva(pontos, passos=4):
    """Curva suave (Catmull-Rom) que passa por todos os pontos."""
    p = [pontos[0], *pontos, pontos[-1]]
    saida = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for k in range(passos):
            t = k / passos
            saida.append(tuple(
                0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t
                       + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
    return saida + [pontos[-1]]


# Prontas aqui porque o desenho roda a cada quadro, o dia inteiro.
CURVA_ERGUIDA, CURVA_CAIDA, CURVA_FORA, CURVA_DENTRO = map(
    _curva, (DE_CIMA_ERGUIDO, DE_CIMA_CAIDO, DE_FORA, DE_DENTRO))


def _tentaculo(curva, lado, fase, agito, now):
    """
    O tentáculo já balançando (a base fica presa e a ponta mexe mais): uma lista de
    (x, y, normal x, normal y, t), com t de 0 na base a 1 na ponta.
    """
    fim = len(curva) - 1
    pontos = []
    for i, (x, y) in enumerate(curva):
        t = i / fim
        onda = now * BALANCO + fase + 3 * t
        pontos.append((lado * (x + agito * t * math.sin(onda)),
                       min(y + agito * t * 0.5 * math.cos(onda), CHAO)))
    saida = []
    for i, (x, y) in enumerate(pontos):
        x0, y0 = pontos[max(i - 1, 0)]
        x1, y1 = pontos[min(i + 1, fim)]
        tam = math.hypot(x1 - x0, y1 - y0) or 1.0
        saida.append((x, y, (y0 - y1) / tam, (x1 - x0) / tam, i / fim))
    return saida


def _pintar_tentaculo(p, tentaculo, base, ponta, cor, dx=0.0, dy=0.0):
    """Faixa que afina de `base` até `ponta` (meia largura), com a ponta redonda."""
    ida, volta = [], []
    for x, y, nx, ny, t in tentaculo:
        r = base + (ponta - base) * t
        ida.append(QPointF(x + nx * r + dx, y + ny * r + dy))
        volta.append(QPointF(x - nx * r + dx, y - ny * r + dy))
    volta.reverse()
    p.setBrush(cor)
    p.drawPolygon(QPolygonF(ida + volta), Qt.WindingFill)
    x, y = tentaculo[-1][:2]
    p.drawEllipse(QPointF(x + dx, y + dy), ponta, ponta)


def _cabeca():
    """Contorno da cabeça, mais larga em cima."""
    c = QPainterPath()
    c.moveTo(0, -43)
    c.cubicTo(24, -43, 36, -28, 35, -12)
    c.cubicTo(34.5, 0, 31, 6, 25, 12)
    c.cubicTo(18, 20, 8, 19, 0, 19)
    c.cubicTo(-8, 19, -18, 20, -25, 12)
    c.cubicTo(-31, 6, -34.5, 0, -35, -12)
    c.cubicTo(-36, -28, -24, -43, 0, -43)
    return c


CABECA = _cabeca()
CABECA_REFLEXO = CABECA.translated(-3, 0).intersected(CABECA)
CABECA_PELE = CABECA.translated(-4.5, 2.2).intersected(CABECA.translated(2.4, 2.6)).intersected(CABECA)


_corpo = {"chave": None, "aparencia": None, "imagem": None}     # o último corpo desenhado (há um pet por vez)


def _imagem_do_corpo(a, pose, now, escala):
    """O corpo sem os olhos, redesenhado só quando muda o quadro, a pose ou o pet."""
    quadro = int(now * QUADROS_CORPO)
    chave = (quadro, round(pose[0], 1), round(pose[1], 1), escala)
    if _corpo["chave"] != chave or _corpo["aparencia"] is not a:
        imagem = QImage(round((BODY_W + 2 * MARGEM) * escala), round((BODY_H + 2 * MARGEM) * escala),
                        QImage.Format_ARGB32_Premultiplied)
        imagem.fill(0)
        p = QPainter(imagem)
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(escala, escala)
        p.translate(BODY_W / 2 + MARGEM, BODY_H / 2 + MARGEM)
        _pintar_corpo(p, a, pose, quadro / QUADROS_CORPO)
        p.end()
        _corpo.update(chave=chave, aparencia=a, imagem=imagem)
    return _corpo["imagem"]


def draw_polvo(p, shape, gaze, blink, emotion, carinho, aparencia, pose, now):
    """Desenha o polvo com centro na origem do painter. `pose` é (altura, agito), como em POSES."""
    a = aparencia
    escala = 2 * p.device().devicePixelRatioF()            # o dobro da tela: girado, continua nítido
    p.save()
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    p.drawImage(QRectF(-BODY_W / 2 - MARGEM, -BODY_H / 2 - MARGEM, BODY_W + 2 * MARGEM, BODY_H + 2 * MARGEM),
                _imagem_do_corpo(a, pose, now, escala))
    p.translate(0, -3)
    p.scale(ESCALA_OLHOS, ESCALA_OLHOS)
    p.setPen(Qt.NoPen)
    desenhar_feicoes(p, shape, gaze, blink, emotion, carinho, a)
    p.restore()


def _pintar_corpo(p, a, pose, now):
    """Tentáculos, cabeça e gravata: tudo menos os olhos."""
    altura, agito = pose
    de_cima = [(c[0] + (e[0] - c[0]) * altura, c[1] + (e[1] - c[1]) * altura)
               for e, c in zip(CURVA_ERGUIDA, CURVA_CAIDA)]

    p.setPen(Qt.NoPen)
    for ordem, curva in enumerate((de_cima, CURVA_FORA, CURVA_DENTRO)):   # de trás para a frente
        par = [_tentaculo(curva, lado, ordem + lado, agito, now) for lado in (-1, 1)]
        for t in par:
            _pintar_tentaculo(p, t, 5.1 + CONTORNO, 1.8 + CONTORNO, a.moldura)
        for t in par:
            _pintar_tentaculo(p, t, 5.1, 1.8, a.tela)
            _pintar_tentaculo(p, t, 3.5, 1.1, a.casca, -0.8, -1.0)      # a sombra sobra embaixo, à direita

    p.setBrush(a.tela)
    p.drawPath(CABECA)
    p.setBrush(a.brilho)
    p.drawPath(CABECA_REFLEXO)
    p.setBrush(a.casca)
    p.drawPath(CABECA_PELE)
    p.save()
    p.translate(-14, -33)
    p.rotate(-32)
    p.setBrush(a.brilho)
    p.drawEllipse(QPointF(0, 0), 5.5, 2.8)
    p.restore()
    p.setPen(QPen(a.moldura, 3.2))
    p.setBrush(Qt.NoBrush)
    p.drawPath(CABECA)
    p.setPen(Qt.NoPen)

    desenhar_acessorio_do_corpo(p, a)
