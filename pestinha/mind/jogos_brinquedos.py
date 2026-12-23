"""
JOGOS_BRINQUEDOS - bolhas de sabão, novelo de lã e caixa de papelão.

Ele brinca sozinho com os três, e você entra se quiser: estourando uma bolha com o cursor, mexendo no novelo,
soltando ele dos fios ou batendo na caixa.
"""

import math
import random

from ..body.toy import push_from_cursor
from ..world.bolhas import Bolha
from ..world.caixa import CAIXA_H, CAIXA_W, Caixa
from ..world.novelo import Fio, Novelo
from .jogo import CHEGOU, Jogo

MARGEM = 80                     # px da borda da tela

# bolhas
BOLHAS = 11
SOPRO_S = 0.32                  # s entre duas bolhas
ALCANCE_PULO = 290              # px acima dele: mais alto que isso, ele só olha
DEDO = 6                        # px em volta do cursor
CORPO = 42                      # px do meio do corpo que estouram uma bolha
MAXIMO_BOLHAS_S = 28.0

# novelo
CHUTES = 4                      # depois destes, ele se enrola
ENROLADO_S = 5.0
SOME_S = 10.0                   # o novelo fica na tela mais este tanto depois da brincadeira
MAXIMO_NOVELO_S = 45.0

# caixa
DISTANCIA_DA_CAIXA = 200        # px dele, ao aparecer
DENTRO_S = 45.0
DENTRO_MAXIMO_S = 150.0         # bater na caixa prolonga, até aqui
FUNDOS = (-52.0, -36.0, 14.0)   # px abaixo do chão (negativo: na ponta dos pés): debruçado, só os olhos, escondido
DORMINDO_PX = -44.0
PRAZO_ANDANDO_S = 14.0
VAZIA_S = 1.5


class Bolhas(Jogo):
    """Ele sopra bolhas e pula para estourar."""

    nome = "bolhas"
    quer_toque = False          # cutucar continua sendo cutucar

    def __init__(self, ctl):
        """Nenhuma bolha ainda."""
        super().__init__(ctl)
        self.bolhas = []
        self.faltam = 0
        self.proxima = 0.0

    def comecar(self, now):
        """Vai soprar uma por uma."""
        self.ir_para("soprar", now)
        self.faltam, self.proxima = BOLHAS, now

    def jogar(self, dt, now, cena):
        """Sopra as que faltam; acaba quando todas estouraram."""
        body = self.ctl.body
        if self.faltam and now >= self.proxima:
            self.faltam -= 1
            self.proxima = now + SOPRO_S
            bolha = Bolha(body.x + random.uniform(-50, 50), body.y - body.extents()[1] - 14, cena.bounds[1])
            bolha.show()
            self.bolhas.append(bolha)
        for bolha in self.bolhas:
            if bolha.idade > 0.7 and bolha.encosta(body.x, body.y, CORPO):       # recém-soprada não estoura nele
                bolha.estourar()
                self.ctl.emocao = "feliz"
        return (not self.faltam and not self.bolhas) or self.ha(now) > MAXIMO_BOLHAS_S

    def mover(self, dt, now, body, cursor, left, right):
        """Corre para baixo da bolha mais fácil e pula."""
        alvos = [(b.centro, b) for b in self.bolhas if b.estourou is None and b.idade > 0.7]
        perto = [c for c, _b in alvos if 0 < body.y - c[1] < ALCANCE_PULO + CORPO]
        if self.faltam or not alvos:
            body.vx = 0.0
            if alvos:
                self.ctl.behavior.look_at(*alvos[-1][0], now)
            return
        if not perto:
            body.vx = 0.0
            self.ctl.behavior.look_at(*max(alvos, key=lambda a: a[0][1])[0], now)       # subiu demais: só olha
            return
        x, y = min(perto, key=lambda c: abs(c[0] - body.x) + 0.4 * (body.y - c[1]))
        self.ctl.behavior.look_at(x, y, now)
        x = min(right - MARGEM, max(left + MARGEM, x))
        if abs(x - body.x) > 30:
            self.ctl.behavior.walk_to(x, 240.0)
        elif now >= self.proximo_pulo:
            self.proximo_pulo = now + 0.5
            self.pular_ate(x, min(ALCANCE_PULO, max(60.0, body.y - y)))

    def objetos(self, dt, now, cena):
        """As bolhas sobem, e o cursor também estoura."""
        for bolha in list(self.bolhas):
            if bolha.idade > 0.3 and bolha.encosta(*cena.cursor, DEDO):
                bolha.estourar()
                self.engajou = self.engajou or self.fase is not None
            if not bolha.tick(dt):
                self.bolhas.remove(bolha)
                bolha.close()
                bolha.deleteLater()

    def janelas(self):
        """Uma por bolha."""
        return self.bolhas

    def recolher(self):
        """Somem todas, sem estouro."""
        for bolha in self.bolhas:
            bolha.close()
            bolha.deleteLater()
        self.bolhas = []


class NoveloDeLa(Jogo):
    """Ele persegue o novelo, se enrola no fio e dá um jeito de sair."""

    nome = "novelo"

    def __init__(self, ctl):
        """O novelo e o fio nascem na primeira brincadeira."""
        super().__init__(ctl)
        self.novelo = self.fio = None
        self.chutes = 0
        self.some_em = None
        self.empurrou = -1e9

    def comecar(self, now):
        """O novelo cai do lado dele, já rolando."""
        if self.novelo is None:
            self.fio, self.novelo = Fio(), Novelo()
        body, (left, _, right, _) = self.ctl.body, self.ctl.cena.bounds
        lado = 1 if body.x < (left + right) / 2 else -1
        self.fio.recolher()
        self.novelo.body.x, self.novelo.body.y = body.x + lado * 110, body.y - 60
        self.novelo.kick(lado * 260.0, -260.0)
        self.novelo.place()
        self.fio.show()
        self.novelo.show()
        self.chutes, self.some_em = 0, None
        self.ir_para("perseguir", now)

    @property
    def quer_toque(self):
        """Só enrolado: clicar nele solta os fios. Fora disso, é cutucada."""
        return self.fase == "enrolado"

    def tocar(self, now):
        """Você ajudou: ele sai na hora."""
        self._soltar(now)

    def jogar(self, dt, now, cena):
        """Conta o tempo enrolado, com ele se contorcendo."""
        if self.novelo.dragging or self.empurrou == now:
            self.engajou = True
        st = self.ctl.state
        if self.fase == "enrolado":
            st.enrolado = min(1.0, self.ha(now) / 0.6)
            st.lean = 9.0 * math.sin(now * 11.0) * st.enrolado
            if self.ha(now) >= ENROLADO_S:
                self._soltar(now)
        elif self.fase == "solto":
            return self.ha(now) > 1.0 and self.ctl.body.grounded
        return self.fase == "perseguir" and self.ha(now) > MAXIMO_NOVELO_S

    def _soltar(self, now):
        """Um pulo com giro, e os fios caem."""
        self.ctl.state.enrolado = self.ctl.state.lean = 0.0
        self.ctl.emocao = "feliz"
        if self.ctl.body.grounded:
            self.ctl.body.jump(0.0, -560.0, 720.0)
        self.ir_para("solto", now)

    def mover(self, dt, now, body, cursor, left, right):
        """Corre até o novelo e dá uma patada; depois de algumas, se enrola."""
        novelo = self.novelo.body
        self.ctl.behavior.look_at(novelo.x, novelo.y, now)
        if self.fase == "enrolado":
            body.vx = 0.0
            if now >= self.proximo_pulo and self.ha(now) > 0.6:
                self.proximo_pulo = now + 0.9
                body.jump(random.uniform(-90, 90), -190.0)
            return
        if self.fase != "perseguir" or self.novelo.dragging:
            body.vx = 0.0
            return
        if body.platform is not None:
            self.descer()
            return
        alcance = body.extents()[0] + self.novelo.body.half_w + 8
        if abs(novelo.x - body.x) > alcance:
            self.ctl.behavior.walk_to(min(right - MARGEM, max(left + MARGEM, novelo.x)), 250.0)
            if abs(min(right - MARGEM, max(left + MARGEM, novelo.x)) - body.x) <= CHEGOU:
                body.vx = 0.0                           # está fora do alcance dele: espera voltar
            return
        body.vx = 0.0
        if novelo.y < body.y - 90 or now < self.proximo_pulo:
            return
        self.proximo_pulo = now + 0.6
        self.chutes += 1
        if self.chutes > CHUTES:
            self.ir_para("enrolado", now)
            return
        lado = 1 if novelo.x >= body.x else -1
        if not left + 220 < novelo.x + lado * 200 < right - 220:
            lado = -lado                                # perto da parede: manda de volta
        self.novelo.kick(lado * random.uniform(380.0, 620.0), -random.uniform(180.0, 380.0))
        body.jump(0.0, -170.0)

    def objetos(self, dt, now, cena):
        """O novelo rola e solta fio; um tempo depois da brincadeira, some."""
        if self.novelo is None or not self.novelo.isVisible():
            return
        empurrou = push_from_cursor(self.novelo, cena.cursor, cena.cursor_vel, now, self.empurrou)
        self.empurrou = empurrou
        corpo = self.novelo.body
        area = next((a for a in cena.areas if a[0] <= corpo.x < a[2] and a[1] <= corpo.y < a[3]), cena.bounds)
        self.novelo.step(dt, area, cena.areas or None, cena.monitores or None)
        self.fio.tick(dt, corpo.x, corpo.y, area[3])
        if self.novelo.dragging and self.some_em is not None:
            self.some_em = now + SOME_S
        if self.some_em is not None and now >= self.some_em:
            self.recolher()

    def acabar(self, now):
        """O novelo ainda fica um pouco."""
        super().acabar(now)
        self.some_em = now + SOME_S

    def janelas(self):
        """O novelo e o fio, depois de criados."""
        return [w for w in (self.novelo, self.fio) if w is not None]

    def recolher(self):
        """Guarda o novelo e o fio."""
        if self.novelo is not None:
            self.novelo.cancel_drag()
            self.novelo.hide()
            self.fio.recolher()
        self.some_em = None


class CaixaDePapelao(Jogo):
    """Ele entra na caixa, espia pela borda e, com sono, dorme lá dentro."""

    nome = "caixa"

    def __init__(self, ctl):
        """A caixa nasce na primeira brincadeira."""
        super().__init__(ctl)
        self.caixa = None
        self.x = 0.0
        self.fundo = 0.0                # quanto ele desceu agora
        self.alvo = 0.0
        self.troca = 0.0                # quando muda de altura
        self.ate = 0.0
        self.some_em = None
        self.bateu = False

    @property
    def quer_toque(self):
        """Dentro da caixa, clicar nele é o mesmo que bater nela."""
        return self.fase == "dentro"

    def comecar(self, now):
        """A caixa aparece no chão, do lado com mais espaço."""
        if self.caixa is None:
            self.caixa = Caixa()
            self.caixa.batida.connect(self._bater)
        body, (left, _, right, bottom) = self.ctl.body, self.ctl.cena.bounds
        lado = 1 if body.x < (left + right) / 2 else -1
        self.x = min(right - CAIXA_W, max(left + CAIXA_W, body.x + lado * DISTANCIA_DA_CAIXA))
        self.caixa.encher(True)
        self.caixa.por(self.x, bottom)
        self.caixa.show()
        self.fundo, self.some_em, self.bateu = 0.0, None, False
        self.ir_para("ir", now)

    def _bater(self):
        """Clicaram na caixa (o Qt avisa fora do ciclo; vale no próximo quadro)."""
        self.bateu = self.fase == "dentro"

    def tocar(self, now):
        """Toc, toc: ele aparece com um pulinho e fica mais um pouco."""
        self.alvo, self.troca = FUNDOS[0], now + 2.0
        self.ate = min(self.desde + DENTRO_MAXIMO_S, max(self.ate, now + 15.0))
        self.ctl.emocao = "feliz"
        if self.ctl.body.grounded:
            self.ctl.body.jump(0.0, -420.0)

    def jogar(self, dt, now, cena):
        """Sobe e desce atrás da borda. Dormindo, fica até acordar."""
        if self.bateu:
            self.bateu = False
            if not cena.dormindo:                       # não se acorda ninguém batendo na caixa
                self.toque(now)
        body, st = self.ctl.body, self.ctl.state
        if self.fase == "ir":
            return self.ha(now) > PRAZO_ANDANDO_S
        if self.fase == "pular":
            if body.vy > 0 and self.caixa.vazia:        # na descida, a caixa passa para a frente dele
                self.caixa.encher(False)
                self.caixa.raise_()
            if body.grounded and self.ha(now) > 0.2:
                self.ir_para("dentro", now)
                self.ate, self.troca = now + DENTRO_S, now
                self.caixa.encher(False)
                self.caixa.raise_()
            return False
        if self.fase == "sair":
            return body.grounded and self.ha(now) > 0.2
        if body.platform is not None:                   # caiu numa janela em vez de no chão
            return True
        body.x, body.vx = self.x, 0.0
        if cena.dormindo:
            self.alvo = DORMINDO_PX
            self.ate = now + 4.0
        elif now >= self.troca:
            self.troca = now + random.uniform(2.0, 5.0)
            self.alvo = random.choice([f for f in FUNDOS if f != self.alvo])
        self.fundo += (self.alvo - self.fundo) * min(1.0, dt * 7.0)
        st.desvio = (0.0, self.fundo)
        chao = body.y + body.extents()[1] if body.grounded else cena.bounds[3]
        st.visivel = (-1e6, -1e6, 1e6, chao)
        if now >= self.ate and body.grounded:
            self._sair(now, cena)
        return False

    def _sair(self, now, cena):
        """Pula para fora, para o lado com mais espaço."""
        self._descobrir()
        lado = 1 if self.x < (cena.bounds[0] + cena.bounds[2]) / 2 else -1
        self.pular_ate(self.x + lado * (CAIXA_W * 0.5 + 90), 130.0)
        self.ir_para("sair", now)

    def _descobrir(self):
        """Ele volta para a frente da caixa, inteiro."""
        self.ctl.state.desvio, self.ctl.state.visivel, self.fundo = (0.0, 0.0), None, 0.0
        self.ctl.state.para_frente = True

    def mover(self, dt, now, body, cursor, left, right):
        """Anda até a caixa e pula para dentro."""
        if self.fase != "ir":
            if self.fase == "dentro":
                self.ctl.behavior.look_at(cursor[0], cursor[1], now)
            return
        self.ctl.behavior.look_at(self.x, body.y, now)
        if body.platform is not None:
            self.descer()
            return
        lado = 1 if body.x < self.x else -1
        ponto = self.x - lado * (CAIXA_W * 0.5 + 60)
        if abs(body.x - self.x) <= CAIXA_W * 0.5 + 60 + CHEGOU:
            self.pular_ate(self.x, CAIXA_H + 70.0)
            self.ir_para("pular", now)
        else:
            self.ctl.behavior.walk_to(ponto, 170.0)

    def objetos(self, dt, now, cena):
        """A caixa vazia some logo depois."""
        if self.some_em is not None and now >= self.some_em:
            self.recolher()

    def acabar(self, now):
        """Interrompido lá dentro, ele reaparece na frente da caixa."""
        super().acabar(now)
        if self.caixa is not None:
            self._descobrir()
            self.caixa.encher(True)
        self.some_em = now + VAZIA_S

    def janelas(self):
        """A caixa, depois de criada."""
        return [self.caixa] if self.caixa is not None else []

    def recolher(self):
        """Guarda a caixa."""
        self.some_em = None
        if self.caixa is not None:
            self.caixa.hide()
