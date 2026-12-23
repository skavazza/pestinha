"""
JOGOS_JUNTOS - esconde-esconde e pega-pega: as brincadeiras que precisam de você, e por isso ele pergunta antes.

No pega-pega ele corre atrás do cursor e nunca encosta nele de verdade. Só com a permissão "Segurar o cursor",
desligada por padrão, ele segura o ponteiro por no máximo SEGURA_CURSOR_S segundos, umas poucas vezes. Ele nunca clica,
não segura com um botão do mouse apertado, e solta na hora se você puxar ou clicar.
"""

import math
import random

from ..ajustes import ESPERA_ESCONDE_S, OPACIDADE_CAMUFLADO, PUXAO_SOLTA_PX, SEGURA_CURSOR_S
from ..core.physics import CLOSE_BUTTONS
from .jogo import CHEGOU, Jogo

RODADAS = 3
SUMIR_S = 0.35
ACHADO_S = 2.2

CORRIDA_MAXIMA_S = 45.0
PEGADAS = 5
PERTO = 66                      # px do meio do corpo ao cursor: pegou
FOLEGO_S = 1.8                  # a vantagem que ele dá depois de pegar
PARADO_S = 9.0                  # cursor parado e fora do alcance por este tanto: acabou
ALCANCE_PULO = 330
SEGURADAS = 3
RUIDO_PX = 2.5                  # diferença entre onde ele pôs o cursor e onde ele está: arredondamento


class EscondeEsconde(Jogo):
    """Ele some e reaparece atrás de uma janela, da borda da tela ou do chão, com um pedaço à mostra."""

    nome = "esconde"
    convida = True
    pergunta = "Esconde-esconde?"

    def __init__(self, ctl):
        """Ninguém escondido ainda."""
        super().__init__(ctl)
        self.rodada = 0
        self.lugar = None               # (tipo, janela ou None)

    def comecar(self, now):
        """Primeira rodada: avisa e some."""
        self.rodada = 0
        self._sumir(now)

    def _sumir(self, now):
        """Avisa, e some no lugar."""
        self.ir_para("avisar", now)
        self.falar("Me acha!", now, 1.3)

    def lugares(self, cena):
        """Onde dá para se esconder agora: atrás das janelas que ele alcança e nas beiradas da tela."""
        left, top, right, bottom = cena.bounds
        folga = self.ctl.body.half_w + 20
        na_tela = [(p[0], max(left, p[1]), min(right, p[2]), p[3]) for p in cena.platforms]
        janelas = [("janela", p) for p in na_tela
                   if p[2] - CLOSE_BUTTONS - p[1] > 2 * folga and top + 60 < p[3] < bottom - 60]
        beiradas = [("esquerda", None), ("direita", None), ("chao", None)]
        return janelas + beiradas + ([("camuflado", None)] if self.ctl.camufla else [])

    def _esconder(self, now, cena):
        """Aparece no lugar novo, já escondido."""
        body, (left, _, right, bottom) = self.ctl.body, cena.bounds
        antes = self.lugar[0] if self.lugar and self.lugar[0] != "janela" else None
        self.lugar = random.choice([lugar for lugar in self.lugares(cena) if lugar[0] != antes])
        tipo, janela = self.lugar
        body.angle = body.omega = body.vx = body.vy = 0.0
        ex, ey = body.extents()
        if tipo == "janela":
            folga = body.half_w + 20
            body.x = random.uniform(janela[1] + folga, janela[2] - CLOSE_BUTTONS - folga)
            body.platform, body.surface = janela[0], janela[3]
        else:
            body.x = left + ex if tipo == "esquerda" else right - ex if tipo == "direita" else \
                random.uniform(left + 120, right - 120)
            body.platform, body.surface = None, bottom
        body.y, body.grounded = body.surface - ey, True
        self.ir_para("escondido", now)

    def tocar(self, now):
        """Achou! (clicar enquanto ele ainda está se escondendo não vale)"""
        if self.fase != "escondido":
            return
        self.rodada += 1
        self._mostrar()
        self.falar("Achou!", now)
        self.ctl.emocao = "feliz"
        self.ctl.body.jump(0.0, -430.0)
        self.ir_para("achado", now)

    def _mostrar(self):
        """Volta a aparecer inteiro."""
        st = self.ctl.state
        st.desvio, st.visivel, st.opacidade, st.lean = (0.0, 0.0), None, 1.0, 0.0

    def jogar(self, dt, now, cena):
        """Some, espia, e uma hora sai sozinho."""
        st, body = self.ctl.state, self.ctl.body
        if self.fase == "avisar" and self.ha(now) > 1.2:
            self.ir_para("sumir", now)
        elif self.fase == "sumir":
            st.opacidade = max(0.0, 1.0 - self.ha(now) / SUMIR_S)
            if self.ha(now) > SUMIR_S + 0.8:
                self._esconder(now, cena)
        elif self.fase == "escondido":
            if self.lugar[0] == "janela" and body.platform != self.lugar[1][0]:
                return self._sair(now, "Ei!")           # fecharam ou mexeram na janela
            st.opacidade = min(1.0, self.ha(now) / 0.4)
            self._espiar(now, cena)
            if self.ha(now) > ESPERA_ESCONDE_S:
                return self._sair(now, "Aqui!")
        elif self.fase == "achado" and self.ha(now) > ACHADO_S and body.grounded:
            if self.rodada >= RODADAS:
                return True
            self._sumir(now)
        elif self.fase == "saiu":
            return self.ha(now) > 1.6
        return False

    def _sair(self, now, texto):
        """Aparece por conta própria. Devolve False: a brincadeira acaba depois do balãozinho."""
        self._mostrar()
        self.falar(texto, now)
        self.ir_para("saiu", now)
        return False

    def _espiar(self, now, cena):
        """O pedaço à mostra vai e volta: entre um terço e pouco mais da metade; com o tempo, aparece mais."""
        st, body = self.ctl.state, self.ctl.body
        ajuda = min(0.18, 0.18 * self.ha(now) / ESPERA_ESCONDE_S)
        mostra = 0.42 + ajuda + 0.10 * math.sin(now * 1.3)
        left, _top, right, _bottom = cena.bounds
        tipo = self.lugar[0]
        if tipo in ("esquerda", "direita"):
            lado = -1 if tipo == "esquerda" else 1
            st.desvio = (lado * 2 * body.half_w * (1 - mostra), 0.0)
            st.visivel = (left, -1e6, right, 1e6)
            st.lean = -lado * 14.0
        elif tipo == "camuflado":
            st.opacidade = min(st.opacidade, OPACIDADE_CAMUFLADO + ajuda + 0.03 * math.sin(now * 1.3))
        else:
            st.desvio = (0.0, 2 * body.half_h * (1 - mostra))
            st.visivel = (-1e6, -1e6, 1e6, body.surface)

    def mover(self, dt, now, body, cursor, left, right):
        """Escondido, não se mexe: só acompanha o cursor com os olhos."""
        super().mover(dt, now, body, cursor, left, right)
        if self.fase != "convidar":
            body.vx = 0.0
            self.ctl.behavior.look_at(cursor[0], cursor[1], now)


class PegaPega(Jogo):
    """Ele corre atrás do cursor. Pegou, comemora e dá uma vantagem."""

    nome = "pega"
    convida = True
    pergunta = "Pega-pega?"
    digitar_encerra = True

    def __init__(self, ctl):
        """Ninguém correndo ainda."""
        super().__init__(ctl)
        self.comecou = self.mexeu_em = 0.0
        self.pegadas = self.seguradas = 0
        self.posto = None               # onde ele deixou o cursor no quadro passado
        self.puxao = 0.0                # quanto você já puxou, em px
        self.visto = None
        self.foge = 1

    @property
    def quer_toque(self):
        """Só o clique que aceita o convite; correndo, clicar nele é cutucar."""
        return self.fase == "convidar"

    def comecar(self, now):
        """Dá a primeira vantagem e corre."""
        self.comecou = self.mexeu_em = now
        self.pegadas = self.seguradas = 0
        self.visto = None
        self.falar("Vou te pegar!", now, 1.2)
        self.ir_para("folego", now)

    def jogar(self, dt, now, cena):
        """Vê se pegou; segurando o cursor, cuida de soltar."""
        body = self.ctl.body
        if self.fase == "segurar":
            self._segurar(dt, now, cena)
            return False
        if self.visto is None or math.dist(self.visto, cena.cursor) > 6:
            self.visto, self.mexeu_em = cena.cursor, now
        if self.fase == "folego":
            if self.ha(now) >= FOLEGO_S:
                if self.pegadas >= PEGADAS or now - self.comecou > CORRIDA_MAXIMA_S:
                    return True
                self.ir_para("correr", now)
            return False
        if math.dist((body.x, body.y), cena.cursor) < PERTO:
            self._pegou(now, cena)
            return False
        return now - self.mexeu_em > PARADO_S or now - self.comecou > CORRIDA_MAXIMA_S + 10.0

    def _pegou(self, now, cena):
        """Comemora; com a permissão, às vezes segura o cursor."""
        self.pegadas += 1
        self.mexeu_em = now
        self.ctl.emocao = "feliz"
        self.falar("Peguei!", now)
        if cena.mover_cursor and self.seguradas < SEGURADAS and not cena.botao_apertado():
            self.seguradas += 1
            self.posto, self.puxao = None, 0.0
            self.foge = 1 if self.ctl.body.x < (cena.bounds[0] + cena.bounds[2]) / 2 else -1
            self.ctl.state.segurando_cursor = True
            self.ir_para("segurar", now)
            return
        if self.ctl.body.grounded:
            self.ctl.body.jump(0.0, -330.0)
        self.ir_para("folego", now)

    def _segurar(self, dt, now, cena):
        """O cursor vai com ele. Um puxão, um clique ou o tempo soltam."""
        if self.posto is not None:
            andou = math.dist(self.posto, cena.cursor)
            self.puxao += andou if andou > RUIDO_PX else 0.0
        if (not cena.mover_cursor or cena.botao_apertado() or self.puxao > PUXAO_SOLTA_PX
                or self.ha(now) >= SEGURA_CURSOR_S):
            self.soltar()
            self.falar("Escapou!" if self.puxao > PUXAO_SOLTA_PX else "Soltei!", now, 1.2)
            self.visto = None
            self.ir_para("folego", now)
            return
        body, (left, top, right, bottom) = self.ctl.body, cena.bounds
        falta = body.x - cena.cursor[0], body.y - cena.cursor[1]
        longe = math.hypot(*falta)
        parte = min(1.0, 900.0 * dt / longe) if longe else 0.0          # puxa, sem dar um salto
        x = min(right - 2, max(left + 1, cena.cursor[0] + falta[0] * parte))
        y = min(bottom - 2, max(top + 1, cena.cursor[1] + falta[1] * parte))
        self.posto = (round(x), round(y))
        cena.mover_cursor(*self.posto)

    def soltar(self):
        """O cursor volta a ser só seu."""
        self.ctl.state.segurando_cursor = False
        self.posto = None

    def acabar(self, now):
        """Qualquer fim solta o cursor."""
        super().acabar(now)
        self.soltar()

    def mover(self, dt, now, body, cursor, left, right):
        """Corre para baixo do cursor e pula quando alcança."""
        super().mover(dt, now, body, cursor, left, right)
        if self.fase == "segurar":
            if not left + 100 < body.x + self.foge * 20 < right - 100:
                self.foge = -self.foge
            body.vx = self.foge * 130.0
            return
        if self.fase != "correr":
            body.vx = 0.0
            return
        self.ctl.behavior.look_at(cursor[0], cursor[1], now)
        if body.platform is not None and cursor[1] > body.y:
            self.descer()
            return
        x = min(right - 70, max(left + 70, cursor[0]))
        acima = body.y - cursor[1]
        if abs(x - body.x) > max(CHEGOU, 34):
            self.ctl.behavior.walk_to(x, 330.0 * max(0.7, self.ctl.behavior.tone.vigor()))
        else:
            body.vx = 0.0
            if 40 < acima < ALCANCE_PULO and now >= self.proximo_pulo:
                self.proximo_pulo = now + 0.9
                self.pular_ate(x, max(50.0, acima))
