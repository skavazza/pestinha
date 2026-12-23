"""O que toda brincadeira tem em comum: fases, convite por balãozinho e um jeito de andar e pular."""

import math

from ..ajustes import ESPERA_CONVITE_S
from ..core.physics import GRAVITY

PULINHO_A_CADA_S = 3.0
CHEGOU = 12                     # px


class Jogo:
    """Uma brincadeira. As de verdade trocam só o que precisam."""

    nome = ""
    convida = False             # precisa de você: pergunta antes de começar
    pergunta = ""               # o texto do balãozinho
    quer_toque = True           # clicar nele é uma jogada, e não uma cutucada
    digitar_encerra = False

    def __init__(self, ctl):
        """Guarda o controlador, por onde vê o corpo, o estado do pet e o mundo."""
        self.ctl = ctl
        self.fase, self.desde = None, 0.0
        self.engajou = False
        self.proximo_pulo = 0.0

    # ---------------- para as brincadeiras trocarem ----------------

    def comecar(self, now):
        """A brincadeira começa de verdade (depois do convite, se houver)."""

    def jogar(self, dt, now, cena):
        """Um quadro, no chão ou no ar. Devolve True quando acaba."""
        return False

    def mover(self, dt, now, body, cursor, left, right):
        """Um passo do corpo, só no chão."""
        if self.fase == "convidar":
            self._chamar(now, body, cursor)

    def objetos(self, dt, now, cena):
        """Os brinquedos soltos, também depois que a brincadeira acabou."""

    def acabar(self, now):
        """Encerrou, por qualquer motivo."""
        self.fase = None

    def recolher(self):
        """Tira da tela tudo o que é dela."""

    def janelas(self):
        """As janelas dela, mesmo escondidas."""
        return []

    # ---------------- comum ----------------

    def preparar(self, now, pedido):
        """Chamado pelo controlador: convida, ou já começa."""
        self.engajou = pedido
        if self.convida and not pedido:
            self.ir_para("convidar", now)
        else:
            self.comecar(now)

    def tick(self, dt, now, cena):
        """Um quadro; o convite sem resposta acaba sozinho, sem frustração."""
        if self.fase == "convidar":
            return now - self.desde >= ESPERA_CONVITE_S
        return self.jogar(dt, now, cena)

    def toque(self, now):
        """Clicaram nele: aceita o convite, ou é uma jogada."""
        self.engajou = True
        if self.fase == "convidar":
            self.ctl.state.balao_until = 0.0
            self.comecar(now)
        else:
            self.tocar(now)

    def tocar(self, now):
        """A jogada de clicar nele."""

    def ir_para(self, fase, now):
        """Troca de fase."""
        self.fase, self.desde = fase, now
        self.proximo_pulo = now

    def ha(self, now):
        """Há quantos segundos está nesta fase."""
        return now - self.desde

    def falar(self, texto, now, segundos=1.6):
        """Um balãozinho curto em cima dele."""
        self.ctl.state.balao_texto, self.ctl.state.balao_until = texto, now + segundos

    def pular_ate(self, x, altura):
        """Pula para cair em x, passando por `altura` px acima do chão dele."""
        body = self.ctl.body
        vy = math.sqrt(2 * GRAVITY * altura)
        body.jump((x - body.x) / (2 * vy / GRAVITY), -vy)

    def descer(self):
        """Em cima de uma janela, ele se deixa cair: estes jogos são no chão."""
        body = self.ctl.body
        body.platform, body.grounded = None, False
        body.y += 8.0
        body.vx, body.vy = 0.0, 120.0

    def _chamar(self, now, body, cursor):
        """Parado, olhando para você, com o balãozinho e um pulinho de vez em quando."""
        body.vx = 0.0
        self.ctl.behavior.look_at(cursor[0], cursor[1], now)
        self.falar(self.pergunta, now, 0.3)
        if now >= self.proximo_pulo:
            self.proximo_pulo = now + PULINHO_A_CADA_S
            body.jump(0.0, -200.0)
