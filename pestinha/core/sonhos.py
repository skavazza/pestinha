"""
SONHOS - dormindo, o pet revive o que aconteceu no dia e fixa na rede o que se repetiu.

Acordado, guarda lembranças: o que houve (carinho, brincadeira, dispensa, castigo) e o que os sentidos
captavam. Dormindo, cada cena volta a entrar na rede, com os motores mudos (quem os silencia é o app).

No fim do sonho, a mudança nas sinapses DESDE O ÚLTIMO SONHO é revista, sentido por sentido:
    apareceu em duas ou mais lembranças, ou combina com o que ele já sabia -> reforçada (REFORCO_SONHO)
    apareceu uma vez só                                                    -> enfraquecida (ESQUECE_SONHO)
O que ele sabia antes não é tocado. Acordado no meio, nada muda e o dia fica para o próximo sono.
"""

import numpy as np

from ..ajustes import CENAS_SONHO, ESQUECE_SONHO, FORCA_SONHO, REFORCO_SONHO
from ..mathutil import valor_real
from ..store import read_json, write_json
from .nervous_system import LEARN_MAX, LEARN_MIN

TIPOS = ("carinho", "brincadeira", "dispensa", "castigo")
SITUACOES = ("WORK", "PLAY", "SOUND", "SOCIAL", "WEB")
LEMBRANCAS_MAXIMO = 40          # as mais antigas saem
MESMA_LEMBRANCA_S = 20.0        # o mesmo acontecimento com pausa menor que isto é um só
PRESENTE = 0.3                  # nível a partir do qual um sentido fez parte da lembrança
MUDANCA_MINIMA = 1e-6


class Sonhos:
    """As lembranças do dia e o sonho em andamento."""

    def __init__(self, brain, arquivo, rede_restaurada):
        """`rede_restaurada`: a rede leu o próprio arquivo. Se não leu, as lembranças salvas não combinam com ela."""
        self.brain = brain
        self.arquivo = arquivo
        self.dia = []                           # [{"tipo", "sentidos": {canal: nível}}]
        self.base = brain.learned.copy()        # o que ele sabia no fim do último sonho
        self.ultima = None                      # (tipo, quando), para juntar o mesmo acontecimento
        self.fila = []                          # cenas que faltam
        self.cena = None                        # lembrança em cena
        self.tempo = 0.0                        # s até a próxima mudança de cena
        self.dormindo = False
        self.sonhou = False                     # já sonhou neste sono
        self._folego = None                     # habituação antes do sonho
        if rede_restaurada:
            self._carregar()

    # ---------------- acordado ----------------

    def lembrar(self, tipo, sentidos, now):
        """Guarda um acontecimento. Chamado a cada passo enquanto ele dura: o mesmo é uma lembrança só."""
        agora = {c: round(min(1.0, float(v)), 2) for c, v in sentidos.items()
                 if v >= PRESENTE and c in self.brain.sensory_names}
        if self.ultima and self.ultima[0] == tipo and now - self.ultima[1] < MESMA_LEMBRANCA_S and self.dia:
            antes = self.dia[-1]["sentidos"]
            for canal, nivel in agora.items():
                antes[canal] = max(nivel, antes.get(canal, 0.0))
        else:
            self.dia = [*self.dia, {"tipo": tipo, "sentidos": agora}][-LEMBRANCAS_MAXIMO:]
        self.ultima = (tipo, now)

    # ---------------- dormindo ----------------

    def tick(self, dt, dormindo, espera, duracao):
        """
        Um passo. `espera`: s de sono antes do sonho; `duracao`: s de cada cena.
        Devolve (fixou, afrouxou) quando o sonho termina, senão None.
        """
        if not dormindo:
            if self.dormindo:
                self._parar()
            self.dormindo = False
            return None
        if not self.dormindo:                   # acabou de adormecer
            self.dormindo, self.sonhou, self.tempo = True, False, espera
        if self.sonhou or not self.dia:
            return None
        self.tempo -= dt
        if self.tempo > 0:
            return None
        if self.cena is None:
            self.fila = self._cenas()
            self._folego = self.brain.p.copy()
        if self.fila:
            self.cena = self.fila.pop(0)
            self.tempo = duracao
            return None
        self._parar()
        self.sonhou = True
        return self._consolidar()

    def sentidos(self):
        """O que entra na rede no lugar do mundo, ou None se ele não está sonhando."""
        if self.cena is None:
            return None
        return {canal: nivel * FORCA_SONHO for canal, nivel in self.cena["sentidos"].items()}

    def _cenas(self):
        """Uma cena por acontecimento e situação, as que mais se repetiram primeiro."""
        grupos = {}
        for lembranca in self.dia:
            grupos.setdefault((lembranca["tipo"], situacao_de(lembranca)), []).append(lembranca)
        return [grupo[-1] for grupo in sorted(grupos.values(), key=len, reverse=True)[:CENAS_SONHO]]

    def _parar(self):
        """Fecha a cena. Sonhar não gasta os sentidos: a habituação volta a ser a de antes."""
        if self._folego is not None:
            np.maximum(self.brain.p, self._folego, out=self.brain.p)
        self.cena, self.fila, self._folego = None, [], None

    def _consolidar(self):
        """Fixa o que se repetiu, afrouxa o que aconteceu uma vez só e começa um dia novo."""
        brain = self.brain
        mudou = brain.learned - self.base
        vezes = np.array([sum(c in lembranca["sentidos"] for lembranca in self.dia) for c in brain.sensory_names])
        fixa = (vezes[:, None] >= 2) | (self.base * mudou > 0)
        novo = np.clip(self.base + mudou * np.where(fixa, REFORCO_SONHO, ESQUECE_SONHO), LEARN_MIN, LEARN_MAX)
        vivas = np.abs(mudou) > MUDANCA_MINIMA
        brain.reescrever(novo)
        self.base = brain.learned.copy()
        self.dia, self.ultima = [], None
        return int((vivas & fixa).sum()), int((vivas & ~fixa).sum())

    # ---------------- persistência ----------------

    def salvar(self):
        """Grava as lembranças ainda não sonhadas e o que ele sabia no fim do último sonho."""
        write_json(self.arquivo, {
            "dia": self.dia,
            "base": {c: [round(float(v), 6) for v in self.base[i]] for i, c in enumerate(self.brain.sensory_names)},
        })

    def _carregar(self):
        """Só vale se tudo estiver certo: uma base errada mexeria em memórias boas."""
        dados = read_json(self.arquivo, default=None)
        try:
            base = np.array([[valor_real(v, LEARN_MIN, LEARN_MAX) for v in dados["base"].get(c, [0.0] * self.base.shape[1])]
                             for c in self.brain.sensory_names])
            if base.shape != self.base.shape:
                return
            dia = [{"tipo": item["tipo"],
                    "sentidos": {c: valor_real(v, 0.0, 1.0) for c, v in item["sentidos"].items()
                                 if c in self.brain.sensory_names}}
                   for item in dados["dia"] if item["tipo"] in TIPOS]
        except (TypeError, KeyError, ValueError, AttributeError):
            return
        self.base, self.dia = base, dia[-LEMBRANCAS_MAXIMO:]


def situacao_de(lembranca):
    """O tipo de programa que estava em uso na lembrança (canal da rede), ou None."""
    presentes = [c for c in SITUACOES if c in lembranca["sentidos"]]
    return max(presentes, key=lembranca["sentidos"].get) if presentes else None
