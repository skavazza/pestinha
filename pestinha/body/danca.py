"""
DANÇA - o movimento de cada jeito de ouvir música: curtir, dançar, gingar, bater cabeça ou relaxar.

É só desenho: o corpo de verdade não sai do lugar. Quem escolhe o jeito, pelo estilo, é core/musica.py. O compasso é
fixo: ele não ouve o áudio, então não segue a batida da música.
"""

import math

from ..ajustes import BATIDA_GRAUS, BATIDA_HZ
from .desenho_rosto import BODY_H

PARADO = (0.0, 0.0, 0.0, 1.0)
OLHOS_CICLO_S, OLHOS_FECHADOS_S = 12.0, 8.0     # relaxando: fecha os olhos por um tempo e dá uma espiada
ANIMADOS = ("dancar", "gingar")                 # jeitos que também agitam os tentáculos do polvo


def passo(jeito, embalo, now, animo=0.0):
    """
    (px para o lado, px para baixo, graus, altura do corpo) do desenho agora. `embalo` vai de 0 (parado) a 1, e gostar
    da música (`animo`, -1 a 1) aumenta o movimento.
    """
    if embalo <= 0:
        return PARADO
    forca = embalo * (1 + animo / 2)
    volta = now * math.tau * BATIDA_HZ
    onda = math.sin(volta)
    if jeito == "dancar":                       # pulinhos, um para cada lado, amassando na chegada
        alto = abs(onda)
        return 3 * onda * forca, -8 * alto * forca, 2 * BATIDA_GRAUS * onda * forca, 1 - 0.07 * (1 - alto) * forca
    if jeito == "gingar":                       # passo para um lado e para o outro
        return 8 * onda * forca, -2 * abs(math.cos(volta)) * forca, -1.7 * BATIDA_GRAUS * onda * forca, 1.0
    if jeito == "agitar":                       # bate cabeça: desce rápido e volta devagar
        desce = max(0.0, math.sin(volta * 1.5)) ** 2
        return 0.0, 3 * desce * forca, 1.3 * BATIDA_GRAUS * math.sin(volta * 0.75) * forca, 1 - 0.10 * desce * forca
    if jeito == "relaxar":                      # quase parado, como quem respira
        return 0.0, 1.5 * math.sin(volta * 0.3) * forca, 0.8 * BATIDA_GRAUS * math.sin(volta * 0.2) * forca, 1.0
    return 0.0, 0.0, BATIDA_GRAUS * onda * forca, 1.0


def olhos_fechados(jeito, embalo, now):
    """Diz se ele está de olhos fechados, curtindo a música."""
    return jeito == "relaxar" and embalo > 0.6 and now % OLHOS_CICLO_S < OLHOS_FECHADOS_S


def aplicar(p, movimento):
    """Leva o movimento para o pintor, com os pés no lugar quando o corpo amassa."""
    x, y, graus, altura = movimento
    p.translate(x, y)
    p.rotate(graus)
    if altura != 1.0:
        p.translate(0, BODY_H / 2)
        p.scale(1 + (1 - altura) / 2, altura)
        p.translate(0, -BODY_H / 2)
