"""
CONVITE - entediado, o pet traz a bolinha até perto do cursor e espera para ver se você quer brincar.

Quem decide a hora é a rede: a vontade de brincar e a curiosidade, só enquanto há tédio. Se você mexer
na bolinha, ele vai buscá-la e traz de novo. Se não mexer, ele desiste sem frustração (nada entra na rede)
e demora mais para chamar outra vez na mesma situação. O costume (core/costumes.py) encurta ou alonga esse
intervalo, que é o que manda na frequência: com tédio, o sorteio sai em segundos. Ele nunca move o cursor nem toma o foco.
"""

import random

from ..ajustes import (ESPERA_CONVITE_S, GANHO_CONVITE, INTERVALO_CONVITE_S, INTERVALO_CONVITE_TESTE_S,
                       RAIO_BOLINHA, RODADAS_CONVITE)
from ..log import log

DISTANCIA_DO_CURSOR = 110       # px entre o cursor e a bolinha, para ela não atrapalhar o clique
FOLGA = 6                       # px entre o corpo e a bolinha que ele leva
MARGEM = 80                     # px da borda da tela
CHEGOU = 12                     # px
VELOCIDADE = 190.0              # px/s
PRAZO_ANDANDO_S = 20.0          # s para buscar ou trazer; depois disso ele segue com o que deu
PULINHO_A_CADA_S = 3.0
ROLANDO = 150.0                 # px/s: acima disso a bolinha ainda está indo embora
BRINCANDO_S = 30.0              # s depois da sua jogada em que levar a bolinha para longe é brincadeira
IGNORADOS_MAXIMO = 3            # cada convite ignorado aumenta o intervalo, até este tanto


class ConviteController:
    """Um convite por vez, em três fases: 'buscar' a bolinha, 'trazer' e 'esperar' por você."""

    def __init__(self, behavior, ball, debug):
        """Guarda o corpo que anda e a bolinha."""
        self.behavior = behavior
        self.ball = ball
        self.debug = debug
        self.fase = None
        self.desde = 0.0
        self.lado = 1                   # para que lado do pet fica o cursor
        self.rodadas = 0
        self.ignorados = {}             # situação -> convites ignorados seguidos
        self.situacao = None            # a de quando ele chamou
        self.terminou = -1e9
        self.intervalo = 0.0
        self.jogou_em = -1e9            # quando você mexeu na bolinha durante um convite
        self.proximo_pulo = 0.0

    @property
    def ativo(self):
        """Diz se há um convite em andamento (outra missão, ou você pegar o pet, encerra o convite)."""
        return self.fase is not None and self.behavior.mission == ("convite", self)

    @property
    def carregando(self):
        """Diz se a bolinha está com ele."""
        return self.ativo and self.fase == "trazer"

    def brincando(self, now):
        """Diz se você acabou de jogar a bolinha com ele: levá-la para longe não é tirar o brinquedo."""
        return now - self.jogou_em < BRINCANDO_S

    # ---------------- ciclo ----------------

    def tick(self, dt, now, *, pode, tedio, rates, empurrou, teste, situacao=None, ganho=1.0,
             escolher=lambda: "bola"):
        """
        Um quadro. `pode`: a situação permite chamar; `empurrou`: o cursor bateu na bolinha agora;
        `situacao` e `ganho`: o que você está fazendo e o costume dela.
        `escolher`: diz de qual brincadeira ele quer chamar; se não for a bolinha, quem a conduz é brincadeiras_ctl.py.
        Devolve o nome dessa outra brincadeira quando chegou a hora dela, "jogou" quando você responde ao convite, "ignorado" quando ele desiste, senão None.
        """
        if self.fase is not None and not self.ativo:
            self._encerrar(now, teste)
        if self.fase is None:
            vontade = rates["PLAYFUL"] + rates["CURIOUS"]
            if pode and tedio > 0 and now >= self.proximo(situacao, ganho) and random.random() < vontade * GANHO_CONVITE * dt:
                nome = escolher()
                if nome != "bola":
                    return nome
                self.comecar(now, situacao)
            return None
        if not pode:
            self.cancelar(now, teste)
            return None
        if self.fase in ("trazer", "esperar") and (self.ball.dragging or empurrou):
            return self._jogou(now, teste)
        if self.fase == "esperar" and now - self.desde >= ESPERA_CONVITE_S:
            respondeu = self.rodadas > 0
            self.contar(self.situacao, respondeu)
            self._encerrar(now, teste)
            if self.debug():
                log("[convite] fim da brincadeira" if respondeu else "[convite] ignorado: ele desiste, sem frustração")
            return None if respondeu else "ignorado"
        return None

    def proximo(self, situacao, ganho=1.0):
        """A partir de quando ele pode chamar de novo nesta situação."""
        return self.terminou + self.intervalo * (1 + self.ignorados.get(situacao, 0)) / ganho

    def contar(self, situacao, respondeu):
        """Um convite respondido zera a conta desta situação; um ignorado soma, até um limite."""
        antes = self.ignorados.get(situacao, 0)
        self.ignorados[situacao] = 0 if respondeu else min(IGNORADOS_MAXIMO, antes + 1)

    def descansar(self, now, teste):
        """Outra brincadeira acabou: o intervalo até o próximo convite conta a partir de agora."""
        self.terminou = now
        self.intervalo = INTERVALO_CONVITE_TESTE_S if teste else INTERVALO_CONVITE_S

    def comecar(self, now, situacao=None):
        """Vai buscar a bolinha para convidar você."""
        self.situacao = situacao
        self.rodadas = 0
        self.behavior.mission = ("convite", self)
        self._fase("buscar", now)
        if self.debug():
            log("[convite] entediado: foi buscar a bolinha")

    def cancelar(self, now, teste=False):
        """Para o convite agora (foco, sono, você começou a digitar...). Não conta como ignorado."""
        if self.fase is not None:
            self._encerrar(now, teste)

    def _jogou(self, now, teste):
        """Você mexeu na bolinha: ele corre atrás e traz de novo, até cansar."""
        self.jogou_em = now
        self.ignorados[self.situacao] = 0
        self.rodadas += 1
        if self.rodadas >= RODADAS_CONVITE:
            self._encerrar(now, teste)
        else:
            self._fase("buscar", now)
        return "jogou"

    def _fase(self, nome, now):
        self.fase = nome
        self.desde = now
        self.proximo_pulo = now

    def _encerrar(self, now, teste):
        """Volta à vida normal e marca quando pode chamar de novo."""
        if self.ativo:
            self.behavior.mission = None
            self.behavior.next_roam = now + 2.0
        self.fase = None
        self.descansar(now, teste)

    # ---------------- movimento (chamado pelo Behavior, com ele no chão e em pé) ----------------

    def mover(self, dt, now, body, cursor, left, right):
        """Um passo da missão: anda até a bolinha, leva até perto do cursor ou espera olhando para você."""
        bola = self.ball.body
        demorou = now - self.desde > PRAZO_ANDANDO_S
        alcance = body.extents()[0] + RAIO_BOLINHA + FOLGA
        if self.fase == "buscar":
            self.behavior.look_at(bola.x, bola.y, now)
            if self.ball.dragging:                      # está na sua mão: ele olha e espera
                self.desde = now
                body.vx = 0.0
            elif demorou:
                self.behavior.mission = None            # não alcança (outro monitor): deixa para lá
            elif abs(bola.x - body.x) > alcance + CHEGOU:
                self._ir(body, min(right - MARGEM, max(left + MARGEM, bola.x)))
            elif bola.grounded and abs(bola.vx) < ROLANDO:
                self.lado = self._lado(body, cursor, alcance, left, right)
                self._fase("trazer", now)
        elif self.fase == "trazer":
            alvo = min(right - MARGEM, max(left + MARGEM, self._destino(cursor, alcance, self.lado)))
            chegou = abs(body.x - alvo) <= CHEGOU
            if chegou:
                body.vx = 0.0
            else:
                self._ir(body, alvo)
            lugar = body.x + self.lado * alcance        # ele empurra a bolinha à frente, sem ela pular de lugar
            bola.x += (lugar - bola.x) * min(1.0, dt * 10.0)
            bola.vx = 0.0
            if (chegou and abs(bola.x - lugar) < CHEGOU) or demorou:
                self._fase("esperar", now)
        else:
            body.vx = 0.0
            self.behavior.look_at(cursor[0], cursor[1], now)
            self.behavior.state.balao_texto, self.behavior.state.balao_until = "Brinca?", now + 0.3
            if now >= self.proximo_pulo:
                self.proximo_pulo = now + PULINHO_A_CADA_S
                body.jump(0.0, -200.0)

    def _destino(self, cursor, alcance, lado):
        """Onde ele para: a bolinha fica entre ele e o cursor."""
        return cursor[0] - lado * (DISTANCIA_DO_CURSOR + alcance)

    def _lado(self, body, cursor, alcance, left, right):
        """Prefere não passar por baixo do cursor; troca de lado se não couber na tela."""
        lado = 1 if cursor[0] > body.x else -1
        cabe = left + MARGEM <= self._destino(cursor, alcance, lado) <= right - MARGEM
        return lado if cabe else -lado

    def _ir(self, body, x):
        """Anda até x sem passar do ponto."""
        if abs(x - body.x) <= CHEGOU:
            body.vx = 0.0
        else:
            self.behavior.walk_to(x, VELOCIDADE * max(0.7, self.behavior.tone.vigor()))
