"""
HUMOR - o estado de fundo do pet: um dia bom o deixa mais animado por horas, um dia ruim mais quieto.

A emoção (emotion.py) passa em segundos; o humor vai de -1 a 1 e volta ao meio-termo em horas, também com o
programa fechado. Cada acontecimento empurra um pouco, e cada vez menos perto dos extremos:

    bom:   V += quanto * (1 - V)          ruim:   V += quanto * (1 + V)

Vira ganhos leves na rede (mais ou menos curiosidade, brincadeira, irritação e tristeza), somados à
personalidade. Dormir até descansar desfaz parte de um dia ruim. Ele nunca comenta o humor com a pessoa.
"""

import math
import time

from ..ajustes import FORCA_HUMOR, SONO_CURA_HUMOR
from ..mathutil import clamp, valor_real
from ..store import read_json, write_json

# acontecimento -> (quanto empurra, por quê). Os contínuos (carinho, incômodo) valem por segundo.
ACONTECIMENTOS = {
    "brincadeira": (0.15, "você brincou com ele"),
    "carinho": (0.012, "você fez carinho"),
    "tarefa": (0.10, "você terminou uma tarefa"),
    "desejo": (0.05, "conseguiu o que queria"),
    "sono": (0.06, "dormiu bem"),
    "musica": (0.012, "tocou uma música de que ele gosta"),
    "dispensa": (-0.06, "a travessura foi dispensada"),
    "castigo": (-0.15, "ficou de castigo"),
    "protesto": (-0.08, "a raiva juntou"),
    "tristeza": (-0.10, "passou um tempo sozinho"),
    "incomodo": (-0.010, "foi muito mexido"),
}
# interneurônio -> sentido do humor bom sobre ele
EFEITO = {"CURIOUS": 1, "PLAYFUL": 1, "FRUSTRATION": -1, "GLOOM": -1}
NOMES = {-2: "muito ruim", -1: "ruim", 0: "normal", 1: "bom", 2: "muito bom"}
FAIXAS = (0.2, 0.55)            # |V| a partir do qual o humor é bom (ou ruim) e muito bom (ou muito ruim)
FOLGA = 0.05                    # quanto precisa passar do limite para mudar de faixa, para não piscar
PASSO_REDE = 0.1                # a rede só é reajustada quando o humor anda este tanto


class Humor:
    """O humor de fundo, de -1 (dia ruim) a 1 (dia bom)."""

    def __init__(self, arquivo, dura):
        """`dura`: segundos para o humor cair a um terço. O tempo com o programa fechado também conta."""
        self.arquivo = arquivo
        self.valor = 0.0
        self.faixa = 0
        self.causa = None               # o último acontecimento, para o monitor
        self._na_rede = 0.0             # valor com que a rede foi ajustada por último
        dados = read_json(arquivo, default=None)
        if isinstance(dados, dict):
            try:
                valor = valor_real(dados["valor"], -1.0, 1.0)
                fechado = max(0.0, time.time() - valor_real(dados["salvo_em"], 0.0, 1e13))
                self.valor = valor * math.exp(-fechado / dura)
            except (KeyError, TypeError, ValueError):
                pass                    # arquivo estragado: humor normal
        self.faixa = faixa_de(self.valor)

    def aconteceu(self, nome, vezes=1.0):
        """Um acontecimento de ACONTECIMENTOS. `vezes` são os segundos, nos contínuos."""
        quanto, self.causa = ACONTECIMENTOS[nome]
        if nome == "sono" and self.valor < 0:
            self.valor *= 1.0 - SONO_CURA_HUMOR
        quanto *= vezes
        self.valor = clamp(self.valor + quanto * (1.0 - self.valor if quanto > 0 else 1.0 + self.valor), -1.0, 1.0)

    def tick(self, dt, dura):
        """Volta devagar ao normal. Devolve True se o humor mudou de faixa por um acontecimento."""
        self.valor *= math.exp(-dt / dura)
        nova = faixa_de(self.valor)
        if nova == self.faixa or faixa_de(self.valor - math.copysign(FOLGA, nova - self.faixa)) == self.faixa:
            return False
        afastou = abs(nova) > abs(self.faixa) or nova * self.faixa < 0
        self.faixa = nova
        return afastou                  # voltar ao normal com o tempo não é notícia

    def ganhos(self):
        """{interneurônio: ganho} do humor de agora, para LIFBrain.ajustar."""
        self._na_rede = self.valor
        return {alvo: 1.0 + sentido * FORCA_HUMOR * self.valor for alvo, sentido in EFEITO.items()}

    def rede_atrasada(self):
        """Diz se o humor já andou o bastante para valer reajustar a rede."""
        return abs(self.valor - self._na_rede) >= PASSO_REDE

    def salvar(self):
        """Grava o valor e quando, para descontar o tempo fechado."""
        write_json(self.arquivo, {"valor": round(self.valor, 4), "salvo_em": time.time()})


def faixa_de(valor):
    """A faixa do humor, de -2 (muito ruim) a 2 (muito bom)."""
    nivel = sum(abs(valor) >= limite for limite in FAIXAS)
    return nivel if valor > 0 else -nivel
