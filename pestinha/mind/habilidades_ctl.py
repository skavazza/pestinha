"""
HABILIDADES_CTL - as habilidades do personagem: nadar pela tela, soltar tinta, camuflar-se e grudar na borda.

Quando usar vem da rede (core/habilidades.py), do menu ou, no caso da tinta, de um susto. Nadando ou grudado, o corpo
flutua (`Body.flutua`): a gravidade espera. Se algo impede (foco, você digitando...), ele desce nadando, sem despencar.
"""

import math
import random

from ..ajustes import (
    CAMUFLADO_S, GANHO_HABILIDADE, GRUDADO_S, INTERVALO_HABILIDADE_S, INTERVALO_HABILIDADE_TESTE_S, NADO_S,
    OPACIDADE_CAMUFLADO,
)
from ..core.habilidades import motor, pesos, vontade
from ..log import log
from ..world.bolhas import Bolha
from ..world.tinta import NuvemDeTinta

MISSAO = "habilidade"
DIGITOU_S = 0.8                 # s de teclado que o fazem descer
PRIMEIRA_S = 120.0              # s depois de abrir o programa, antes da primeira

CICLO_S = 0.95                  # uma braçada: junta os tentáculos, avança e desliza
IMPULSO = 330.0                 # px/s de cada braçada
AGUA = 1.5                      # 1/s: quanto a água freia
VELOCIDADE_MAXIMA = 520.0
INCLINA = 62.0                  # graus, nadando depressa para o lado
LONGE_DO_CURSOR = 190           # px: mais perto que isso, ele se afasta
CHEGOU = 70
DESCE, DESCE_DEPRESSA = 170.0, 330.0        # px/s
BOLHINHAS = dict(raios=(4, 9), vida=(0.9, 1.8))

SOBE = 95.0                     # px/s, subindo pela borda
INCOMODA_S = 1.6                # s com o cursor em cima do lugar onde ele grudou
ACHOU = 85                      # px do cursor ao polvo camuflado
FUGA_S = 2.2


class HabilidadesController:
    """A habilidade em andamento, a tinta e as bolhinhas que ainda estão na tela."""

    def __init__(self, body, behavior, state, tem, debug):
        """`tem`: as habilidades deste personagem (nenhuma, na maioria)."""
        self.body, self.behavior, self.state, self.tem, self.debug = body, behavior, state, tem, debug
        self.atual, self.fase, self.desde, self.comecou = None, None, 0.0, 0.0
        self.pedido = False
        self._acabou = False                # uma acabou, também fora do ciclo (menu): falta contar o intervalo
        self.emocao = None                  # emoção curta que ela pede (o app aplica)
        self.area = None
        self.objetos = []                   # nuvens e bolhinhas
        self.proxima = None                 # quando pode vir a próxima, por vontade dele
        self.alvos = []
        self._ciclo = self._perto = self._teclas = 0.0
        self._lado = 1
        self._viu_longe = self._pressa = False

    @property
    def ativo(self):
        """Há uma habilidade em uso? (pegar o pet ou dar outra missão a ele encerra)"""
        return self.atual is not None and self.behavior.mission == (MISSAO, self)

    def janelas(self):
        """A tinta e as bolhinhas (não são lugar de pousar)."""
        return [w for w in self.objetos if w.isVisible()]

    # ---------------- começo e fim ----------------

    def comecar(self, nome, now, bounds, cursor, tinta=None, pedido=False):
        """Começa uma habilidade. `tinta`: a cor da nuvem."""
        self.encerrar()
        self.atual, self.pedido, self.area = nome, pedido, tuple(bounds)
        self.comecou, self.emocao = now, None
        self._teclas = self._perto = 0.0
        self._viu_longe = self._pressa = False
        self.behavior.mission = (MISSAO, self)
        self.behavior.windup = None
        self.state.lean = self.state.lean_target = 0.0
        if nome == "camuflar":
            self._fase("camuflado", now)
        else:
            self._flutuar()
            getattr(self, f"_comecar_{nome}")(now, cursor, tinta)
        if self.debug():
            log(f"[habilidade] {nome}" + (" (pedida)" if pedido else ""))

    def encerrar(self):
        """Para agora. No ar, a gravidade volta a valer."""
        if self.atual is None:
            return
        self.atual, self.fase, self._acabou = None, None, True
        self.body.flutua = False
        if self.behavior.mission == (MISSAO, self):
            self.behavior.mission = None
        self.state.opacidade, self.state.lean, self.state.balao_until = 1.0, 0.0, 0.0

    def parar(self, now):
        """Para com calma: se está no ar, desce nadando."""
        if self.body.flutua and self.ativo:
            if self.fase != "descer":
                self._fase("descer", now)
            self._pressa = True
        else:
            self.encerrar()

    def limpar(self):
        """Tira da tela a tinta e as bolhinhas."""
        for objeto in self.objetos:
            objeto.hide()
            objeto.deleteLater()
        self.objetos = []

    def recolher(self):
        """Ele vai sumir da tela: encerra já com ele no chão, para não despencar quando voltar."""
        if self.body.flutua and self.area:
            self.body.vx = self.body.vy = 0.0
            self.body.y = self.area[3] - self.body.half_h - 2
        self.encerrar()
        self.state.nado = (0.0, 0.0)
        self.limpar()

    def descansar(self, now, teste):
        """O intervalo até a próxima, por vontade dele, conta a partir de agora."""
        self.proxima = now + (INTERVALO_HABILIDADE_TESTE_S if teste else INTERVALO_HABILIDADE_S)

    def _contar_intervalo(self, now, teste):
        """Uma vez por habilidade, depois que ela acaba."""
        if self._acabou:
            self._acabou = False
            self.descansar(now, teste)

    def _flutuar(self):
        """Sai do chão sem dever nada à gravidade."""
        body = self.body
        body.flutua, body.grounded, body.platform = True, False, None
        body.angle = body.omega = 0.0
        self._ciclo = 1.0                       # a primeira braçada é agora

    def _fase(self, nome, now):
        """Troca de fase."""
        self.fase, self.desde = nome, now

    # ---------------- ciclo ----------------

    def sortear(self, dt, now, hz, teste):
        """Parado e sem impedimento: qual habilidade ele resolve usar neste quadro, ou None. `hz`: os motores."""
        if self.proxima is None:
            self.proxima = now + (INTERVALO_HABILIDADE_TESTE_S if teste else PRIMEIRA_S)
        opcoes = {nome: peso for nome, peso in pesos(hz).items() if nome in self.tem}
        if not opcoes or now < self.proxima or random.random() >= vontade(hz) * GANHO_HABILIDADE * dt:
            return None
        return random.choices(list(opcoes), list(opcoes.values()))[0]

    motivo = staticmethod(motor)

    def tick(self, dt, now, areas, cursor, pode, digitando, teste):
        """Um quadro: move o corpo, a tinta e as bolhinhas."""
        vivos = []
        for objeto in self.objetos:
            if objeto.tick(dt):
                vivos.append(objeto)
            else:
                objeto.hide()
                objeto.deleteLater()
        self.objetos = vivos
        nadando = self.ativo and self.body.flutua and self.fase not in ("subir", "pendurado")
        self._pose(dt, nadando)
        if self.atual is None:
            self._contar_intervalo(now, teste)
            return
        self._teclas = max(0.0, self._teclas + (dt if digitando else -dt))
        if not self.ativo or self.body.held or self.body.grounded and self.atual != "camuflar":
            self.encerrar()
        elif self.area not in areas:            # mudaram os monitores
            self.encerrar()
        elif not pode or self._teclas >= DIGITOU_S:
            self.parar(now)
        if self.atual is not None:
            getattr(self, "_" + self.fase)(dt, now, cursor)
        if self.atual is None:
            self._contar_intervalo(now, teste)
            return
        if self.body.flutua:
            self._conter()
        self._corrigir_olhar()

    def mover(self, dt, now, body, cursor, left, right):
        """Chamado pelo Behavior com ele no chão: camuflado, não se mexe; só acompanha o cursor com os olhos."""
        body.vx = 0.0
        self.behavior.look_at(cursor[0], cursor[1], now)

    def _pose(self, dt, nadando):
        """Os tentáculos: juntos no impulso, abrindo enquanto ele desliza; fora da água, voltam ao normal."""
        quanto, abre = self.state.nado
        alvo = max(0.0, min(1.0, (self._ciclo - 0.35) / 0.55))
        quanto += ((1.0 if nadando else 0.0) - quanto) * min(1.0, 7.0 * dt)
        abre += (alvo - abre) * min(1.0, 14.0 * dt)
        self.state.nado = (quanto, abre) if quanto > 0.02 else (0.0, 0.0)

    def _corrigir_olhar(self):
        """Os olhos giram junto com o corpo inclinado; isto mantém o olhar no ponto certo da tela."""
        a = math.radians(self.state.lean)
        gx, gy = self.state.gaze
        self.state.gaze = gx * math.cos(a) + gy * math.sin(a), gy * math.cos(a) - gx * math.sin(a)

    def _conter(self):
        """Não deixa sair da área em que ele começou."""
        body, (left, top, right, bottom) = self.body, self.area
        deitado = self.fase in ("subir", "pendurado")
        ex, ey = (body.half_h, body.half_w) if deitado else (body.half_w, body.half_h)
        x, y = min(right - ex, max(left + ex, body.x)), min(bottom - ey, max(top + ey, body.y))
        if x != body.x:
            body.x, body.vx = x, 0.0
        if y != body.y:
            body.y, body.vy = y, 0.0
        body.omega = 0.0

    # ---------------- nadar ----------------

    def _nadar_ate(self, dt, alvo, cursor, forca=1.0):
        """Uma braçada de cada vez até `alvo`, desviando do cursor. Devolve True quando chega."""
        body = self.body
        dx, dy = alvo[0] - body.x, alvo[1] - body.y
        dist = math.hypot(dx, dy) or 1.0
        self._ciclo += dt * forca / CICLO_S
        if self._ciclo >= 1.0:
            self._ciclo %= 1.0
            impulso = IMPULSO * forca * min(1.0, 0.35 + dist / 260)
            body.vx += dx / dist * impulso
            body.vy += dy / dist * impulso
            self._soltar_bolhinha()
        fora = body.x - cursor[0], body.y - cursor[1]
        longe = math.hypot(*fora) or 1.0
        if longe < LONGE_DO_CURSOR:
            empurra = 1500.0 * (1 - longe / LONGE_DO_CURSOR) * dt
            body.vx += fora[0] / longe * empurra
            body.vy += fora[1] / longe * empurra
        self._agua(dt)
        self._inclinar(dt, INCLINA * max(-1.0, min(1.0, body.vx / 300.0)))
        return dist < CHEGOU

    def _agua(self, dt):
        """A água freia, e há um limite de velocidade."""
        body, freio = self.body, math.exp(-AGUA * dt)
        body.vx, body.vy = body.vx * freio, body.vy * freio
        rapidez = math.hypot(body.vx, body.vy)
        if rapidez > VELOCIDADE_MAXIMA:
            body.vx, body.vy = body.vx * VELOCIDADE_MAXIMA / rapidez, body.vy * VELOCIDADE_MAXIMA / rapidez

    def _inclinar(self, dt, graus):
        """A cabeça vai na frente, aos poucos."""
        self.state.lean += (graus - self.state.lean) * min(1.0, 4.5 * dt)

    def _soltar_bolhinha(self):
        """Uma bolhinha perto da cabeça."""
        bolha = Bolha(self.body.x + random.uniform(-30, 30), self.body.y - 20, self.area[1], **BOLHINHAS)
        self.objetos.append(bolha)
        bolha.show()

    def _comecar_nadar(self, now, cursor, _tinta):
        """Sorteia por onde vai passar: pontos altos e baixos, de um lado para o outro."""
        left, top, right, bottom = self.area
        lado = 1 if self.body.x < (left + right) / 2 else -1
        largura, altura = right - left, bottom - top
        self.alvos = []
        for k in range(8):
            fundo = lado if k % 2 == 0 else -lado
            self.alvos.append(((left + right) / 2 + fundo * largura * random.uniform(0.12, 0.4),
                               top + altura * random.uniform(0.18, 0.75)))
        self._fase("passeio", now)

    def _passeio(self, dt, now, cursor):
        """De ponto em ponto; os que ficaram perto do cursor, ele pula."""
        alvo = self.alvos[0]
        if math.dist(alvo, cursor) < LONGE_DO_CURSOR or self._nadar_ate(dt, alvo, cursor):
            self.alvos.pop(0)
        if not self.alvos or now - self.comecou >= NADO_S:
            self._fase("descer", now)

    def _descer(self, dt, now, cursor):
        """Afunda devagar até o chão, com os tentáculos abertos."""
        body = self.body
        self._ciclo = min(0.95, self._ciclo + dt)
        self._agua(dt)
        body.vy += ((DESCE_DEPRESSA if self._pressa else DESCE) - body.vy) * min(1.0, 3.0 * dt)
        self._inclinar(dt, 0.0)
        if body.y + body.half_h >= self.area[3] - 4:
            body.vy = min(body.vy, 60.0)
            self.encerrar()
            self.behavior.next_roam = now + 2.0

    # ---------------- tinta ----------------

    def _comecar_tinta(self, now, cursor, cor):
        """Solta a nuvem onde está e escolhe para onde fugir: para longe do cursor, se houver espaço."""
        body = self.body
        left, top, right, _bottom = self.area
        nuvem = NuvemDeTinta(body.x, body.y, cor)
        self.objetos.append(nuvem)
        nuvem.show()
        lado = 1 if body.x >= cursor[0] else -1
        espaco = right - body.x if lado > 0 else body.x - left
        if espaco < 260:
            lado = -lado
        self.alvos = [(min(right - 80, max(left + 80, body.x + lado * 480)), max(top + 90, body.y - 170))]
        self._fase("fuga", now)

    def _fuga(self, dt, now, cursor):
        """Duas ou três braçadas fortes, e desce."""
        if self._nadar_ate(dt, self.alvos[0], cursor, forca=1.6) or now - self.desde >= FUGA_S:
            self._fase("descer", now)

    # ---------------- camuflagem ----------------

    def _camuflado(self, dt, now, cursor):
        """Some aos poucos e espera; o cursor em cima dele o revela."""
        st, body = self.state, self.body
        body.vx = 0.0
        parte = min(1.0, (now - self.desde) / 1.3)
        st.opacidade = 1.0 - (1.0 - OPACIDADE_CAMUFLADO) * parte
        dist = math.dist(cursor, (body.x, body.y))
        self._viu_longe = self._viu_longe or dist > ACHOU * 1.6
        if parte >= 1.0 and self._viu_longe and dist < ACHOU:
            self.emocao = "feliz"
            st.balao_texto, st.balao_until = "Me achou!", now + 1.6
            body.jump(0.0, -330.0)
            self._fase("revelado", now)
        elif now - self.desde >= CAMUFLADO_S:
            self._fase("revelado", now)

    def _revelado(self, dt, now, cursor):
        """Volta à cor."""
        self.state.opacidade = min(1.0, self.state.opacidade + 3.0 * dt)
        if now - self.desde >= 1.7:
            self.encerrar()

    # ---------------- borda da tela ----------------

    def _comecar_grudar(self, now, cursor, _tinta):
        """Escolhe a borda mais perto; se o cursor está por lá, a outra."""
        left, top, right, bottom = self.area
        self._lado = -1 if self.body.x < (left + right) / 2 else 1
        borda = left if self._lado < 0 else right
        if abs(cursor[0] - borda) < 260:
            self._lado = -self._lado
        borda = left if self._lado < 0 else right
        self.alvos = [(borda - self._lado * self.body.half_h, top + (bottom - top) * 0.68)]
        self._fase("ate_a_borda", now)

    def _ate_a_borda(self, dt, now, cursor):
        """Nada até encostar as ventosas."""
        self._nadar_ate(dt, self.alvos[0], cursor)
        body, borda = self.body, self.area[0] if self._lado < 0 else self.area[2]
        if abs(body.x - borda) <= body.half_w + 8:
            body.vx = body.vy = 0.0
            self._fase("subir", now)
        elif now - self.desde >= NADO_S:
            self._fase("descer", now)

    def _segurar(self, dt, now, cursor, balanco=0.0):
        """Deitado na parede, com a cabeça para dentro da tela. Devolve True se o cursor precisa daquele lugar."""
        body, st = self.body, self.state
        borda = self.area[0] if self._lado < 0 else self.area[2]
        body.vx = 0.0
        body.x += (borda - self._lado * body.half_h - body.x) * min(1.0, 8.0 * dt)
        self._inclinar(dt * 1.6, -self._lado * 90.0 + balanco)
        perto = math.dist(cursor, (body.x, body.y)) < 105 and not st.caressing(now) and not st.pressing
        self._perto = self._perto + dt if perto else 0.0
        return self._perto >= INCOMODA_S

    def _subir(self, dt, now, cursor):
        """Sobe aos puxões, uma ventosa de cada vez."""
        body = self.body
        _left, top, _right, bottom = self.area
        passo = max(0.0, math.sin((now - self.desde) * 6.0))
        body.vy = -SOBE * 2.0 * passo
        if self._segurar(dt, now, cursor):
            self._fase("descer", now)
        elif body.y <= top + max(150.0, 0.24 * (bottom - top)):
            body.vy = 0.0
            self._fase("pendurado", now)

    def _pendurado(self, dt, now, cursor):
        """Fica lá em cima, balançando e olhando; depois se solta."""
        self.body.vy = 0.0
        if self._segurar(dt, now, cursor, 5.0 * math.sin(now * 1.4)) or now - self.desde >= GRUDADO_S:
            self._fase("descer", now)
