"""
BRINCADEIRAS - de qual brincadeira a pessoa gosta mais, aprendido com o que ela topa.

Para cada brincadeira guarda um valor de -1 a 1 que anda um pouco na direção de cada resultado (Rescorla-Wagner,
como em costumes.py). A escolha é um sorteio com peso: o gosto do personagem (pets/*.json) vezes o que ele aprendeu
sobre você, vezes o que combina com ele agora: com sono, a caixa; animado, o pega-pega; curioso, o novelo.
Nenhuma chega a zero, então ele sempre volta a tentar as menos queridas. Quem decide a HORA de brincar
é a rede, em mind/convite.py; aqui só se escolhe do QUÊ.
"""

import math
import random

from ..ajustes import EVIDENCIA_COSTUME, FORCA_ESTADO, FORCA_PREFERENCIA, TAXA_PREFERENCIA
from ..mathutil import clamp, valor_real
from ..store import read_json, write_json

NOMES = {"bola": "Bolinha", "bolhas": "Bolhas de sabão", "novelo": "Novelo de lã", "caixa": "Caixa de papelão",
         "esconde": "Esconde-esconde", "pega": "Pega-pega"}
PEDIU, TOPOU, SOZINHO, RECUSOU = 0.6, 1.0, -0.15, -0.5      # o que cada resultado vale
CONTAGEM_MAXIMA = 999
CLARAMENTE = 0.3

# faixas medidas com tédio: animado só depois de carinho ou com um brinquedo por perto; curioso com novidades na tela
ANIMADO_HZ, CURIOSO_HZ = (4.0, 10.0), (10.0, 22.0)
SONO_ENERGIA = (0.6, 0.2)       # energia em que o sono começa a pesar, e em que pesa tudo
PREGUICA = 0.7                  # com todo o sono, quanto o pega-pega perde


def _parte(valor, faixa):
    """Onde o valor está na faixa, de 0 a 1."""
    return clamp((valor - faixa[0]) / (faixa[1] - faixa[0]))


def sono(energia):
    """De 0 a 1: quanto o cansaço pesa na escolha."""
    return _parte(energia, SONO_ENERGIA)


def combina(rates, energia):
    """{brincadeira: peso} do estado dele agora; as que faltam valem 1. `rates`: Hz da rede."""
    cansado = sono(energia)
    return {"caixa": 1 + FORCA_ESTADO * cansado,
            "pega": (1 + FORCA_ESTADO * _parte(rates["PLAYFUL"], ANIMADO_HZ)) * (1 - PREGUICA * cansado),
            "novelo": 1 + FORCA_ESTADO * _parte(rates["CURIOUS"], CURIOSO_HZ)}


class Preferencias:
    """O quanto você gosta de cada brincadeira, pelo que já aconteceu."""

    def __init__(self, arquivo):
        """Lê o que foi aprendido; o que estiver estragado é ignorado, item por item."""
        self.arquivo = arquivo
        self.valores = {}               # brincadeira -> (V, quantos resultados)
        dados = read_json(arquivo, default=None)
        for nome in NOMES if isinstance(dados, dict) else ():
            try:
                v, n = dados[nome]
                self.valores[nome] = valor_real(v, -1.0, 1.0), int(valor_real(n, 1, CONTAGEM_MAXIMA))
            except (KeyError, TypeError, ValueError):
                continue

    def aprender(self, nome, resultado):
        """Um resultado de -1 (não queria) a 1 (gostou)."""
        v, n = self.valores.get(nome, (0.0, 0))
        self.valores[nome] = v + TAXA_PREFERENCIA * (clamp(resultado, -1.0, 1.0) - v), min(CONTAGEM_MAXIMA, n + 1)

    def peso(self, nome):
        """Quanto multiplicar o gosto do pet: 1 = ainda não sabe, ou tanto faz."""
        return math.exp(FORCA_PREFERENCIA * self.valores.get(nome, (0.0, 0))[0])

    def escolher(self, gostos, estado=None):
        """
        Sorteia uma das brincadeiras possíveis agora, ou None. `gostos`: {nome: gosto do pet}; `estado`: ver combina().
        """
        estado = estado or {}
        pesos = {nome: gosto * self.peso(nome) * estado.get(nome, 1.0) for nome, gosto in gostos.items() if gosto > 0}
        return random.choices(list(pesos), list(pesos.values()))[0] if pesos else None

    def preferida(self):
        """O nome da brincadeira de que você claramente mais gosta, ou None se ainda não dá para dizer."""
        nome, (v, n) = max(self.valores.items(), key=lambda item: item[1][0], default=(None, (0.0, 0)))
        return NOMES[nome].lower() if n >= EVIDENCIA_COSTUME and v >= CLARAMENTE else None

    def salvar(self):
        """Grava {brincadeira: [V, quantos]}."""
        write_json(self.arquivo, {nome: [round(v, 4), n] for nome, (v, n) in self.valores.items()}, indent=1)
