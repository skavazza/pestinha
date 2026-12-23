"""
SOSSEGO - o que ele faz quieto, por desejo: descansar na poltrona, tomar café, comer biscoito, observar e refletir.

São conduzidos como as brincadeiras (mind/brincadeiras_ctl.py), uma por vez, e param pelos mesmos motivos. Nada aqui
pede a sua atenção. Observar é só olhar para o cursor: ele não lê o que está na tela.
"""

import random

from ..ajustes import BISCOITO_S, CAFE_S, OBSERVAR_S, POLTRONA_S, REFLETIR_S
from ..world.poltrona import ASSENTO, POLTRONA_W, Poltrona
from .brincadeiras_ctl import BrincadeirasController
from .jogo import CHEGOU, Jogo

DISTANCIA = 190                 # px dele até onde a poltrona aparece
PRAZO_ANDANDO_S = 12.0
VAZIA_S = 1.2                   # a poltrona some este tanto depois que ele sai
PENSAMENTO_S = 5.0              # cada pensamento, refletindo
DORMINDO_MAIS_S = 4.0           # acordou: fica mais um instante


class Sentado(Jogo):
    """A poltrona aparece, ele sobe, fica um tempo e desce. As de verdade dizem quanto tempo e o que ele faz lá."""

    quer_toque = False
    dura = 0.0

    def __init__(self, ctl):
        """A poltrona é uma só, de todos."""
        super().__init__(ctl)
        self.x, self.ate, self.some_em = 0.0, 0.0, None

    def comecar(self, now):
        """A poltrona aparece no chão, do lado com mais espaço."""
        body, (left, _, right, bottom) = self.ctl.body, self.ctl.cena.bounds
        lado = 1 if body.x < (left + right) / 2 else -1
        margem = POLTRONA_W / 2
        self.x = min(right - margem, max(left + margem, body.x + lado * DISTANCIA))
        poltrona = self.ctl.poltrona(criar=True)
        poltrona.por(self.x, bottom)
        poltrona.show()
        self.ctl.state.para_frente = True
        self.ctl.dono = self
        self.some_em = None
        self.ir_para("ir", now)

    def fazer(self, now, passou):
        """O que ele faz sentado. `passou`: de 0 a 1 do tempo."""

    def jogar(self, dt, now, cena):
        """Sobe, fica e desce. Dormindo, fica até acordar."""
        body, st = self.ctl.body, self.ctl.state
        if self.fase == "ir":
            return self.ha(now) > PRAZO_ANDANDO_S
        if self.fase in ("subir", "descer"):
            parte = min(1.0, self.ha(now) / 0.45)
            st.desvio = (0.0, -ASSENTO * (parte if self.fase == "subir" else 1 - parte))
            if not body.grounded or self.ha(now) <= 0.45:
                return False
            if self.fase == "descer":
                return True
            self.ir_para("dentro", now)
            self.ate = now + self.dura
        if body.platform is not None:                   # caiu numa janela em vez de no chão
            return True
        body.x, body.vx = self.x, 0.0
        st.desvio = (0.0, -ASSENTO)
        if cena.dormindo:
            self.ate = max(self.ate, now + DORMINDO_MAIS_S)
            st.lanche = None
        else:
            self.fazer(now, min(1.0, self.ha(now) / self.dura))
        if now >= self.ate and body.grounded:
            self.ctl.realizou = self.nome
            st.lanche, st.pensamento_ate = None, 0.0
            lado = 1 if self.x < (cena.bounds[0] + cena.bounds[2]) / 2 else -1
            self.pular_ate(self.x + lado * (POLTRONA_W / 2 + 50), 90.0)
            self.ir_para("descer", now)
        return False

    def mover(self, dt, now, body, cursor, left, right):
        """Anda até a poltrona e pula em cima; sentado, olha para onde quer."""
        if self.fase == "dentro":
            self.olhar(now, cursor)
        if self.fase != "ir":
            return
        self.ctl.behavior.look_at(self.x, body.y, now)
        if body.platform is not None:
            self.descer()
        elif abs(body.x - self.x) <= POLTRONA_W / 2 + 20 + CHEGOU:
            self.pular_ate(self.x, 95.0)
            self.ir_para("subir", now)
        else:
            self.ctl.behavior.walk_to(self.x, 150.0)

    def olhar(self, now, cursor):
        """Para onde ele olha sentado: de vez em quando para você."""
        if int(now / 7) % 3 == 0:
            self.ctl.behavior.look_at(cursor[0], cursor[1], now)

    def objetos(self, dt, now, cena):
        """A poltrona vazia some logo depois, se nenhuma outra cena a pegou."""
        if self.some_em is not None and now >= self.some_em:
            self.recolher()

    def acabar(self, now):
        """Acabou, ou foi interrompido: ele volta ao chão, na frente da poltrona."""
        super().acabar(now)
        self.some_em = now + VAZIA_S

    def recolher(self):
        """Guarda a poltrona, se foi esta cena que a pôs na tela."""
        self.some_em = None
        poltrona = self.ctl.poltrona()
        if poltrona is not None and self.ctl.dono is self:
            poltrona.hide()

    def janelas(self):
        """A poltrona, quando é desta cena."""
        poltrona = self.ctl.poltrona()
        return [poltrona] if poltrona is not None and self.ctl.dono is self else []


class Descansar(Sentado):
    """Só fica. Com pouca energia, cochila ali mesmo."""

    nome, dura = "poltrona", POLTRONA_S


class Cafe(Sentado):
    """Uma xícara, gole a gole."""

    nome, dura = "cafe", CAFE_S

    def fazer(self, now, passou):
        """A xícara esvazia."""
        self.ctl.state.lanche = ("cafe", passou)


class Observar(Sentado):
    """Acompanha o cursor com os olhos."""

    nome, dura = "observar", OBSERVAR_S

    def olhar(self, now, cursor):
        """Sempre para onde você está mexendo."""
        self.ctl.behavior.look_at(cursor[0], cursor[1], now)


class Refletir(Sentado):
    """Pensa, uma coisa de cada vez, no que aconteceu com ele."""

    nome, dura = "refletir", REFLETIR_S

    def comecar(self, now):
        """Embaralha os pensamentos do dia; sem nenhum, só reticências."""
        super().comecar(now)
        temas = list(dict.fromkeys(self.ctl.temas))
        random.shuffle(temas)
        self.temas = ["refletir", *temas]

    def fazer(self, now, passou):
        """O pensamento da vez, com uma pausa entre um e outro."""
        vez, resto = divmod(self.ha(now), PENSAMENTO_S)
        if resto < PENSAMENTO_S * 0.8:
            self.ctl.state.pensamento, self.ctl.state.pensamento_ate = self.temas[int(vez) % len(self.temas)], now + 0.3

    def olhar(self, now, cursor):
        """Para o alto, longe."""
        body = self.ctl.body
        self.ctl.behavior.look_at(body.x + 160, body.y - 260, now)


class Biscoito(Jogo):
    """Um biscoito, comido em pé, onde ele estiver."""

    nome = "biscoito"
    quer_toque = False

    def comecar(self, now):
        """Já com o biscoito na mão."""
        self.ir_para("comer", now)

    def jogar(self, dt, now, cena):
        """Mordida a mordida."""
        self.ctl.state.lanche = ("biscoito", min(1.0, self.ha(now) / BISCOITO_S))
        if self.ha(now) < BISCOITO_S:
            return False
        self.ctl.realizou = self.nome
        self.ctl.emocao = "contente"
        return True

    def mover(self, dt, now, body, cursor, left, right):
        """Parado enquanto come."""
        body.vx = 0.0


class SossegoController(BrincadeirasController):
    """A cena de sossego em andamento. `realizou` diz qual ele levou até o fim, para o app ler e apagar."""

    missao = "desejo"
    tipos = (Descansar, Cafe, Biscoito, Observar, Refletir)

    def __init__(self, *args):
        """Sem poltrona até a primeira vez."""
        self._poltrona, self.dono = None, None
        self.realizou = None
        self.temas = ()                 # no que ele pode pensar, refletindo: nomes de body/desenho_desejos.py
        super().__init__(*args)

    def poltrona(self, criar=False):
        """A janela da poltrona, ou None se ainda não foi preciso."""
        if self._poltrona is None and criar:
            self._poltrona = Poltrona()
        return self._poltrona

    @property
    def pode_dormir(self):
        """Está na poltrona, onde pode cochilar."""
        return self.ativo and self.atual.nome == "poltrona" and self.atual.fase == "dentro"

    def encerrar(self, now):
        """Além do resto, larga a xícara e o pensamento."""
        if self.atual is not None:
            self.state.lanche, self.state.pensamento_ate = None, 0.0
        super().encerrar(now)
