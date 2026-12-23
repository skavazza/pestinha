"""
BRINCADEIRAS_CTL - uma brincadeira por vez: começa, conduz e encerra (as de cada tipo estão em mind/jogos_*.py).

Quem chama é o app: porque você pediu no menu, ou porque ele ficou entediado (mind/convite.py decide a hora).
Entrar na brincadeira conta uma vez; não entrar nunca vira frustração. Pegar o pet, foco, tela cheia, protesto
ou castigo encerram na hora, e tudo volta ao lugar.
"""

from dataclasses import dataclass, field

from ..log import log
from .jogos_brinquedos import Bolhas, CaixaDePapelao, NoveloDeLa
from .jogos_juntos import EscondeEsconde, PegaPega

DIGITOU_S = 0.8                 # s de teclado que encerram uma brincadeira; um clique parado parece tecla e dura 0,3 s


@dataclass
class Cena:
    """O que as brincadeiras precisam saber do mundo neste quadro."""
    bounds: tuple                       # área útil do monitor do pet
    cursor: tuple
    cursor_vel: tuple = (0.0, 0.0)
    platforms: list = field(default_factory=list)       # [(janela, esquerda, direita, topo)]
    areas: list = field(default_factory=list)
    monitores: list = field(default_factory=list)
    mover_cursor: object = None         # função(x, y), só com a permissão; None = nunca mexe no cursor
    botao_apertado: object = None       # função() -> bool, usada só com a de cima
    dormindo: bool = False


class BrincadeirasController:
    """A brincadeira em andamento e os brinquedos que ainda estão na tela. (mind/sossego.py reaproveita isto.)"""

    missao = "brincadeira"
    tipos = (Bolhas, NoveloDeLa, CaixaDePapelao, EscondeEsconde, PegaPega)

    def __init__(self, body, behavior, state, debug):
        """Cria as brincadeiras; as janelas delas só nascem quando são usadas."""
        self.body, self.behavior, self.state, self.debug = body, behavior, state, debug
        self.jogos = {tipo.nome: tipo(self) for tipo in self.tipos}
        self.camufla = False            # este personagem sabe se camuflar: vale no esconde-esconde
        self.atual = None
        self.pedido = False             # foi você quem pediu
        self.situacao = None            # o que você fazia quando ele chamou
        self.cena = None
        self.contou = False
        self.acabou = False             # uma acabou, por qualquer motivo: o app conta o descanso e apaga isto
        self.emocao = None              # emoção curta que o jogo pede (o app aplica)
        self._tocado = False
        self._teclas = 0.0              # s recentes de teclado

    @property
    def ativo(self):
        """Há uma brincadeira em andamento? (outra missão, ou você pegar o pet, encerra)"""
        return self.atual is not None and self.behavior.mission == (self.missao, self)

    @property
    def na_caixa(self):
        """Ele está dentro da caixa, onde pode dormir."""
        return self.ativo and self.atual.nome == "caixa" and self.atual.fase == "dentro"

    @property
    def digitar_encerra(self):
        """Esta brincadeira para se você começar a digitar? (os convites, todos)"""
        return self.atual.digitar_encerra or self.atual.fase == "convidar"

    def brinquedo_perto(self):
        """De 0 a 1: o quanto há um brinquedo ao alcance dele (vira o mesmo sentido da bolinha perto)."""
        return 0.7 if self.ativo and self.atual.nome != "esconde" else 0.0

    # ---------------- começo e fim ----------------

    def comecar(self, nome, now, cena, situacao=None, pedido=False):
        """Começa uma brincadeira. As que precisam de você perguntam antes, a não ser que você tenha pedido."""
        self.encerrar(now)
        self._teclas, self._tocado = 0.0, False
        self.atual, self.cena = self.jogos[nome], cena
        self.pedido, self.situacao, self.contou, self.emocao = pedido, situacao, False, None
        self.behavior.mission = (self.missao, self)
        self.atual.preparar(now, pedido)
        if self.debug():
            log(f"[{self.missao}] {nome}" + (" (pedida)" if pedido else ""))

    def encerrar(self, now):
        """Para agora e devolve o pet ao normal. Os brinquedos soltos somem sozinhos depois."""
        if self.atual is None:
            return
        jogo, self.atual, self.acabou = self.atual, None, True
        jogo.acabar(now)
        if self.behavior.mission == (self.missao, self):
            self.behavior.mission = None
            self.behavior.next_roam = now + 2.0
        st = self.state
        st.desvio, st.visivel, st.opacidade = (0.0, 0.0), None, 1.0
        st.enrolado, st.lean, st.lean_target = 0.0, 0.0, 0.0
        st.segurando_cursor, st.balao_until = False, 0.0

    def recolher(self, now):
        """Escondido, desligado ou em pausa: encerra e tira tudo da tela."""
        self.encerrar(now)
        for jogo in self.jogos.values():
            jogo.recolher()

    def janelas(self):
        """As janelas de brinquedo que estão na tela (não são lugar de pousar)."""
        return [w for jogo in self.jogos.values() for w in jogo.janelas() if w.isVisible()]

    # ---------------- ciclo ----------------

    def tocou(self):
        """Você clicou no pet. Devolve True se o clique foi para a brincadeira (e não uma cutucada)."""
        if not self.ativo or not self.atual.quer_toque:
            return False
        self._tocado = True             # tratado no próximo quadro, junto com o resto
        return True

    def tick(self, dt, now, cena, pode, digitando=False):
        """
        Um quadro. `pode`: a situação deixa brincar agora. Devolve "topou" quando você entra na brincadeira,
        "sozinho" ou "recusou" quando ela acaba sem você, senão None.
        """
        self.cena = cena
        for jogo in self.jogos.values():
            jogo.objetos(dt, now, cena)
        if self.atual is None:
            return None
        self._teclas = max(0.0, self._teclas + (dt if digitando else -dt))
        if not self.ativo or not pode or (self.digitar_encerra and self._teclas >= DIGITOU_S):
            self.encerrar(now)
            return None
        tocado, self._tocado = self._tocado, False
        if tocado:
            self.atual.toque(now)
        acabou = self.atual.tick(dt, now, cena)
        if self.atual.engajou and not self.contou:
            self.contou = True
            if acabou:
                self.encerrar(now)
            return "topou"
        if acabou:
            resultado = None if self.contou or self.pedido else "recusou" if self.atual.convida else "sozinho"
            self.encerrar(now)
            return resultado
        return None

    def mover(self, dt, now, body, cursor, left, right):
        """Um passo do corpo, chamado pelo Behavior com ele no chão e em pé."""
        self.atual.mover(dt, now, body, cursor, left, right)
