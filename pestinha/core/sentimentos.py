"""
SENTIMENTOS - as contas do painel de sentimentos: o que pesa agora, o que acalma e a última hora.

Raiva e tristeza são os dois acúmulos de core/protesto.py. Aqui só se lê: nada disto muda o pet. A última hora
fica na memória do programa e some ao fechar.
"""

import math
from collections import deque

from ..ajustes import ALIVIO_CARINHO
from .porque import empurram

AMOSTRA_S = 15.0
HORA_S = 3600.0
FALHA_S = 60.0                  # sem amostra por mais que isto (pausado, suspenso): a linha do gráfico se interrompe
SUBIDA_MINIMA = 0.02            # por amostra; menos que isso não é um acontecimento
ALVOS = {"raiva": "FRUSTRATION", "tristeza": "GLOOM"}


def pesando(brain, quantas=3):
    """Os sentidos que mais alimentam a frustração e o desânimo agora: [(sentido, "raiva" ou "tristeza", 0 a 1)]."""
    achados = {}
    for sentimento, alvo in ALVOS.items():
        for sentido, forca in empurram(brain, alvo):
            if sentido in brain.sensory_names and forca > achados.get(sentido, ("", 0.0))[1]:
                achados[sentido] = sentimento, forca
    maiores = sorted(achados.items(), key=lambda a: -a[1][1])[:quantas]
    topo = maiores[0][1][1] if maiores else 1.0
    return [(sentido, sentimento, forca / topo) for sentido, (sentimento, forca) in maiores]


def ate_subir(insatisfacao, limiar, forca, sobe, desce):
    """Segundos até `limiar` se o sentimento continuar assim; infinito se não está subindo, None se já chegou."""
    if insatisfacao >= limiar:
        return None
    ritmo = forca / sobe - 1.0 / desce
    return (limiar - insatisfacao) / ritmo if ritmo > 0 else math.inf


def ate_acalmar(insatisfacao, limiares, folga, desce):
    """Segundos até voltar à paz: (com carinho, só com o tempo e sem provocação)."""
    falta = max(0.0, insatisfacao - max(0.0, limiares[0] - folga))
    return falta / (ALIVIO_CARINHO + 1.0 / desce), falta * desce


class UltimaHora:
    """Uma amostra de raiva e tristeza a cada AMOSTRA_S, com o que mais pesava nela."""

    def __init__(self):
        """Começa vazia: não há nada gravado de antes."""
        self.pontos = deque(maxlen=int(HORA_S / AMOSTRA_S) + 1)      # (quando, raiva, tristeza, sentido ou None)
        self._olhou = -math.inf
        self._pesou = {}                                            # sentido -> quanto pesou desde a última amostra

    def tick(self, agora, raiva, tristeza, brain):
        """Chamar sempre; olha a rede uma vez por segundo e guarda uma amostra de vez em quando."""
        if agora - self._olhou < 1.0:
            return
        self._olhou = agora
        for sentido, forca in empurram(brain, "FRUSTRATION") + empurram(brain, "GLOOM"):
            if sentido in brain.sensory_names:
                self._pesou[sentido] = self._pesou.get(sentido, 0.0) + forca
        if not self.pontos or agora - self.pontos[-1][0] >= AMOSTRA_S:
            self.pontos.append((agora, raiva, tristeza, max(self._pesou, key=self._pesou.get) if self._pesou else None))
            self._pesou = {}

    def trechos(self, agora):
        """As amostras da última hora em pedaços sem falha: [[(quando, raiva, tristeza)]]."""
        pedacos, antes = [], -math.inf
        for quando, raiva, tristeza, _sentido in self.pontos:
            if agora - quando <= HORA_S:
                if quando - antes > FALHA_S:
                    pedacos.append([])
                pedacos[-1].append((quando, raiva, tristeza))
                antes = quando
        return pedacos

    def maior_subida(self, agora):
        """O pior momento da hora: (quando, "raiva" ou "tristeza", sentido ou None). None se nada subiu de verdade."""
        melhor, quanto = None, SUBIDA_MINIMA
        pontos = [p for p in self.pontos if agora - p[0] <= HORA_S]
        for antes, depois in zip(pontos, pontos[1:]):
            if depois[0] - antes[0] > FALHA_S:
                continue
            for i, sentimento in ((1, "raiva"), (2, "tristeza")):
                if depois[i] - antes[i] >= quanto:
                    melhor, quanto = (depois[0], sentimento, depois[3]), depois[i] - antes[i]
        return melhor
