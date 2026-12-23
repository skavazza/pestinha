"""
PALAVRAS - a área da rede que aprende o que cada palavra faz o pet sentir.

São NEURONIOS neurônios de disparo ligados à rede dele. Cada palavra acende sempre os mesmos ATIVOS, metade
escolhida pela palavra inteira e metade pelo começo dela: "brincar" e "brincadeira" dividem neurônios, e o que
ele aprende com uma vale um pouco para a outra. As sinapses para PLAYFUL, CALM, FRUSTRATION e GLOOM nascem
zeradas. Se algo acontece logo depois de você falar, elas mudam pela diferença entre o que ele sentiu e o que
a palavra já fazia esperar:

    dW = TAXA_PALAVRA * recência * (sentiu - esperava)

É associação, como um cachorro com "passear". Quem entende frases é core/frases.py: as regras viram a palavra
negada do avesso, e o sentimento lido pela IA local acende a rede direto (`entender`) e ensina um pouco as palavras.
Guarda as palavras, nunca as frases, e ignora qualquer coisa com números (senhas, telefones).
"""

import hashlib
import math
import re

import numpy as np

from ..ajustes import FORCA_PALAVRA, TAXA_FRASE, TAXA_PALAVRA
from ..mathutil import valor_real
from ..store import read_json, write_json
from .frases import FORTES, FRACAS, NEGACOES, SENTIMENTOS, analisar, termos

# Medido: com 2048 neurônios, depois de 100 palavras 40% das novas já despertavam algo por engano.
NEURONIOS, ATIVOS = 8192, 8
TAXA_HZ = 60.0                  # disparo de um neurônio de palavra enquanto ele escuta
OUVE_S = 3.0                    # s que a fala fica acesa na rede
ESCUTA_S = 20.0                 # s em que um acontecimento ainda se liga ao que foi dito
RECENCIA_S = 12.0
DESGASTE = 0.05                 # dita sem acontecer nada, a palavra perde este tanto do que lembrava
PALAVRAS_MAXIMO = 300
FALA_MAXIMA = 120               # letras por fala
CONHECE = 0.2                   # a partir daqui a palavra já desperta algo

ALVOS = ("PLAYFUL", "CALM", "FRUSTRATION", "GLOOM")
# o que cada acontecimento faz sentir, na ordem de ALVOS
SENTIDO = {"brincadeira": (1.0, 0.0, 0.0, 0.0), "carinho": (0.0, 1.0, 0.0, 0.0),
           "dispensa": (0.0, 0.0, 1.0, 0.0), "castigo": (0.0, 0.0, 0.5, 0.7), "tristeza": (0.0, 0.0, 0.0, 1.0)}
# o que uma palavra negada desperta: a diversão perdida vira tristeza, a bronca que não vem vira calma
AVESSO = np.array([[0.0, 0.0, 0.0, 0.7], [0.0, 0.0, 0.0, 0.7], [0.0, 0.7, 0.0, 0.0], [0.0, 0.7, 0.0, 0.0]])
VAZIAS = NEGACOES | FORTES | FRACAS | set("a o e as os um uma uns umas de do da dos das em no na nos nas por para pra pro com sem que se eu tu "
             "ele ela voce voces nos me te lhe meu minha seu sua isso isto esse essa este esta aquele aquela ao aos "
             "ou mas mais muito ja la aqui ali agora vai vou vamos ser foi era esta estou tem ter nao sim so ate "
             "como quando onde quem qual hoje vem venha bora pode quer".split())


def separar(texto):
    """As palavras que contam de um texto: minúsculas, sem acento, sem as vazias e sem nada que tenha número."""
    achadas = [t for t in termos(str(texto)[:FALA_MAXIMA]) if re.fullmatch(r"[a-z]{2,20}", t) and t not in VAZIAS]
    return list(dict.fromkeys(achadas))


def neuronios_de(palavra):
    """Os neurônios que a palavra acende: sempre os mesmos, em qualquer computador."""
    escolhidos = []
    for semente in (palavra[:5] + "*", palavra):
        for i in range(64):
            if len(escolhidos) >= (ATIVOS // 2 if semente.endswith("*") else ATIVOS):
                break
            n = int.from_bytes(hashlib.blake2b(f"{semente}{i}".encode(), digest_size=4).digest(), "big") % NEURONIOS
            if n not in escolhidos:
                escolhidos.append(n)
    return escolhidos


class Palavras:
    """Os neurônios de palavras de um pet, o que eles aprenderam e a última fala que ele ouviu."""

    def __init__(self, brain, arquivo):
        """Liga a área à rede. O que estiver estragado no arquivo é ignorado por inteiro: ele começa sem saber nada."""
        self.brain, self.arquivo = brain, arquivo
        self.pesos = np.zeros((NEURONIOS, len(ALVOS)))      # quanto cada neurônio lembra cada sentimento
        self.vistas = {}                # palavra -> quantas vezes ouviu
        self.fala = []                  # palavras da última fala
        self.desde = 0.0                # s desde a última fala
        self._ligados = set()           # acontecimentos que esta fala já aprendeu
        self.negadas = set()            # as que vieram depois de um "não"
        self._empurra = np.zeros((0, len(ALVOS)))   # o que cada neurônio aceso desperta: só os acesos são calculados
        self._prob = 0.0                # chance de cada um disparar em 1 ms
        self._luz = 0.0                 # s até a fala se apagar da rede
        sorteio = np.random.default_rng(brain.seed + 3)
        self.saida = np.zeros((len(ALVOS), brain.Nl))       # de cada sentimento para os neurônios dele
        for i, nome in enumerate(ALVOS):
            p = brain.pool(nome)
            inicio = p["start"] - brain.Ns
            self.saida[i, inicio:inicio + p["n"]] = FORCA_PALAVRA * sorteio.lognormal(0.0, 0.25, p["n"])
        self._carregar()

    # ---------------- ouvir ----------------

    def ouvir(self, texto):
        """Você falou. Devolve as palavras que contaram."""
        self._encerrar_fala()
        self.fala = separar(texto)
        negadas, intensidade, _pedido = analisar(str(texto)[:FALA_MAXIMA])
        self.negadas = negadas & set(self.fala)
        self.desde, self._ligados = 0.0, set()
        for palavra in self.fala:
            self.vistas[palavra] = self.vistas.pop(palavra, 0) + 1       # as mais recentes ficam no fim
        while len(self.vistas) > PALAVRAS_MAXIMO:
            self.esquecer(next(iter(self.vistas)))
        if self.fala:
            self._acender([self.pesos[neuronios_de(p)] @ (AVESSO if p in self.negadas else np.eye(len(ALVOS)))
                           for p in self.fala], intensidade / math.sqrt(len(self.fala)))     # frase longa não grita
        return self.fala

    def _acender(self, empurra, forca):
        """Põe neurônios na rede por OUVE_S."""
        self._empurra, self._prob, self._luz = np.vstack(empurra), TAXA_HZ * 0.001 * forca, OUVE_S
        self.brain.ouvido = self

    def entender(self, palavras, sentimento):
        """A IA leu a frase que tinha estas palavras: ele sente isso agora, e elas aprendem um pouco."""
        alvo = np.array(SENTIMENTOS[sentimento])
        if not alvo.any():
            return
        self._acender([np.tile(alvo, (ATIVOS, 1))], 1.0)
        if self.fala == palavras:
            self._ligados.add("frase")                  # a fala teve resultado: não desgasta
        if palavras:
            self._ensinar(palavras, alvo, TAXA_FRASE)

    def corrente(self, rng):
        """Um passo de 1 ms: quem disparou e quanto isso empurra a rede (chamado por LIFBrain)."""
        return (rng.random(len(self._empurra)) < self._prob) @ self._empurra @ self.saida

    def tick(self, dt):
        """O tempo passa: a fala se apaga da rede e, depois, deixa de se ligar ao que acontece."""
        self._luz -= dt
        if self._luz <= 0:
            self.brain.ouvido = None
        self.desde += dt
        if self.fala and self.desde >= ESCUTA_S:
            self._encerrar_fala()

    def _encerrar_fala(self):
        """A fala acabou. Se nada aconteceu depois dela, as palavras perdem um pouco do que lembravam."""
        if self.fala and not self._ligados:
            for palavra in (p for p in self.fala if p not in self.negadas):
                self.pesos[neuronios_de(palavra)] *= 1.0 - DESGASTE
        self.fala, self.brain.ouvido = [], None

    # ---------------- aprender ----------------

    def aconteceu(self, tipo):
        """Algo de SENTIDO aconteceu agora: liga ao que você acabou de dizer. Uma vez por fala. Diz se aprendeu."""
        if not self.fala or tipo in self._ligados:
            return False
        self._ligados.add(tipo)
        ensinaveis = [p for p in self.fala if p not in self.negadas]     # "não vamos passear" não fala mal de passear
        if not ensinaveis:
            return False
        self._ensinar(ensinaveis, np.array(SENTIDO[tipo]), TAXA_PALAVRA * math.exp(-self.desde / RECENCIA_S))
        return True

    def _ensinar(self, palavras, alvo, taxa):
        """Anda na direção de `alvo`; o que as palavras juntas já fazem esperar é descontado."""
        esperado = np.mean([self.sente(p) for p in palavras], axis=0)
        for neuronio in {n for p in palavras for n in neuronios_de(p)}:
            self.pesos[neuronio] += taxa * (alvo - esperado)
        np.clip(self.pesos, 0.0, 1.5, out=self.pesos)

    def sente(self, palavra):
        """O que a palavra desperta agora, na ordem de ALVOS (0 = nada, 1 = tudo)."""
        return self.pesos[neuronios_de(palavra)].mean(axis=0)

    def conhecidas(self):
        """O que ele já associou: [(palavra, sentimento, força)], a mais forte primeiro."""
        saida = []
        for palavra in self.vistas:
            v = self.sente(palavra)
            if v.max() >= CONHECE:
                saida.append((palavra, ALVOS[int(v.argmax())], float(v.max())))
        return sorted(saida, key=lambda item: -item[2])

    def esquecer(self, palavra=None):
        """Esquece uma palavra ou, sem dizer qual, todas."""
        if palavra is None:
            self.pesos[:] = 0.0
            self.vistas, self.fala, self.brain.ouvido = {}, [], None
        elif self.vistas.pop(palavra, None) is not None:
            self.pesos[neuronios_de(palavra)] = 0.0

    # ---------------- persistência ----------------

    def salvar(self):
        """Grava as palavras (nunca as frases) e o que cada neurônio lembra."""
        write_json(self.arquivo, {"vistas": self.vistas, "pesos": {
            str(n): np.round(self.pesos[n], 4).tolist() for n in np.flatnonzero(self.pesos.any(axis=1))}})

    def _carregar(self):
        """Lê o que foi aprendido, só se tudo estiver certo."""
        dados = read_json(self.arquivo, default=None)
        try:
            vistas = {p: int(valor_real(n, 1, 1e9)) for p, n in dados["vistas"].items() if separar(p) == [p]}
            pesos = np.zeros_like(self.pesos)
            for n, linha in dados["pesos"].items():
                pesos[int(valor_real(int(n), 0, NEURONIOS - 1))] = [valor_real(v, 0.0, 1.5) for v in linha]
        except (TypeError, KeyError, ValueError, AttributeError):
            return
        if len(vistas) <= PALAVRAS_MAXIMO:
            self.vistas, self.pesos = vistas, pesos
