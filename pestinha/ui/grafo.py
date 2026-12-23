"""
GRAFO VIVO - o cérebro em 3D, no monitor neural: dá para girar e aproximar.

Cada ponto é um neurônio e acende quando dispara de verdade; os riscos coloridos são sinais correndo
pelas ligações. O nome de uma população aparece enquanto ela está ativa. As linhas claras são o que
este pet aprendeu com você. A rede anda aos saltos (cada atualização do app); aqui os
disparos gravados são reproduzidos aos poucos, para o movimento ficar contínuo.

As regiões são ilustrativas (a rede do pet não tem anatomia). Ideia inspirada no Brain Atlas
(github.com/colorpulse6/brain-atlas, licença MIT).
"""

import numpy as np
from PySide6.QtCore import QLineF, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap

from ..core.grafo import GIRO, INCLINA, aprendidas, ligacoes, projetar
from ..core.grafo_posicoes import CASCA, POSICOES
from ..core.nervous_system import RASTER_BIN_MS
from .estilo import CARTAO, TEXTO
from .rotulos import nome_canal

APAGA_S = 0.16                  # quanto tempo o brilho de um disparo leva para cair
VIAGEM_S = 0.38                 # tempo de um sinal percorrer a linha
MAX_SINAIS = 500                # sinais na tela ao mesmo tempo
FILA_FOLGADA = 12               # colunas do raster à espera; acima disso, a reprodução acelera
NOME_HZ = 3.0                   # taxa em que o nome da população aparece
TONS = 8                        # níveis de brilho desenhados
PLANOS = 4                      # fatias de profundidade: a mais longe é a mais apagada
ZOOM_MIN, ZOOM_MAX = 0.6, 6.0
RAD_POR_PX = 0.008              # quanto cada pixel arrastado gira


def _mistura(a, b, t):
    """A cor entre `a` e `b`."""
    return QColor(*(round(x + (y - x) * t) for x, y in zip(a.getRgb()[:3], b.getRgb()[:3])))


class GrafoVivo:
    """Guarda o brilho dos neurônios e os sinais em trânsito, e desenha tudo dentro de uma área."""
    def __init__(self, brain, cores):
        """`cores`: {tipo de neurônio: QColor}, as mesmas do resto do monitor."""
        self.brain = brain
        self.cores = cores
        self.linhas = ligacoes(brain)
        self.pos = np.array(POSICOES, dtype=float) / 1000.0
        self.casca = np.array(CASCA, dtype=float) / 1000.0
        grau = np.bincount(self.linhas[:, 0], minlength=brain.N) + 0.3 * np.bincount(self.linhas[:, 1], minlength=brain.N)
        self.raio = 1.7 + 0.55 * np.sqrt(grau)
        self.saidas = [self.linhas[self.linhas[:, 0] == i, 1] for i in range(brain.N)]
        cinza = QColor("#5d6774")
        self.pinceis = {t: [_mistura(cinza, _mistura(cor, TEXTO, 0.25 * k / (TONS - 1)), 0.45 + 0.55 * k / (TONS - 1))
                            for k in range(TONS)] for t, cor in cores.items()}
        self.halos = {t: QColor(cor.red(), cor.green(), cor.blue(), 60) for t, cor in cores.items()}
        self.rng = np.random.default_rng()
        self._fundo = None
        self._chave = None
        self.girando = False                                # arrastando agora: o fundo sai simplificado, para acompanhar a mão
        self.vista_inicial()
        self.reiniciar()

    # ---------------- câmera ----------------

    def vista_inicial(self):
        """Volta ao ângulo e ao tamanho do começo."""
        self.giro, self.inclina, self.zoom = GIRO, INCLINA, 1.0
        self.desvio = np.zeros(2)                           # do centro do cérebro ao centro da área, em pixels

    def girar(self, dx, dy):
        """Gira conforme o mouse andou, em pixels: a parte da frente acompanha o cursor."""
        self.giro -= dx * RAD_POR_PX
        self.inclina = max(-1.5, min(1.5, self.inclina - dy * RAD_POR_PX))

    def aproximar(self, passos, ponto, area):
        """Zoom da roda do mouse; o que está sob o cursor fica no lugar."""
        antes = self.zoom
        self.zoom = max(ZOOM_MIN, min(ZOOM_MAX, antes * 1.15 ** passos))
        alvo = np.array([ponto.x() - area.center().x(), ponto.y() - area.center().y()])
        self.desvio = alvo - (alvo - self.desvio) * self.zoom / antes
        limite = np.array([area.width(), area.height()]) / 2 * self.zoom
        self.desvio = np.clip(self.desvio, -limite, limite)      # não deixa o cérebro se perder fora da área

    def reiniciar(self):
        """Apaga tudo e passa a acompanhar a rede a partir de agora."""
        self.brilho = np.zeros(self.brain.N)
        self.sinais = np.zeros((0, 2), dtype=int)
        self.fase = np.zeros(0)
        self.rotulo = np.zeros(len(self.brain.pools))
        self.fila = []
        self._visto = int(self.brain.time_ms // RASTER_BIN_MS)
        self._sobra = 0.0

    def avancar(self, dt):
        """Reproduz os disparos gravados desde a última vez e move os sinais. `dt` em segundos."""
        ate = int(self.brain.time_ms // RASTER_BIN_MS)
        novas = min(ate - self._visto, len(self.brain.raster))
        if novas > 0:
            self.fila += list(self.brain.raster)[-novas:]
        self._visto = ate
        self._sobra += dt * 1000.0 / RASTER_BIN_MS * (1.0 + len(self.fila) // FILA_FOLGADA)
        quantas = int(self._sobra)
        self._sobra -= quantas
        agora, self.fila = self.fila[:quantas], self.fila[quantas:]

        self.brilho *= np.exp(-dt / APAGA_S)
        self.fase += dt / VIAGEM_S
        andando = self.fase < 1.0
        self.sinais, self.fase = self.sinais[andando], self.fase[andando]
        if agora:
            disparou = np.logical_or.reduce(agora)
            partem = [(i, j) for i in np.nonzero(disparou & (self.brilho < 0.35))[0]
                      for j in self.saidas[i] if self.rng.random() < 0.5][:max(0, MAX_SINAIS - len(self.fase))]
            if partem:
                self.sinais = np.concatenate([self.sinais, np.array(partem)])
                self.fase = np.concatenate([self.fase, np.zeros(len(partem))])
            self.brilho[disparou] = 1.0
        quer = self.brain.pool_rate > NOME_HZ
        self.rotulo += (quer - self.rotulo) * min(1.0, dt * 6.0)

    # ---------------- desenho ----------------

    def _preparar(self, area, densidade):
        """Projeta os neurônios e pinta o fundo (contorno, linhas e neurônios em repouso), só se algo mudou."""
        novas = aprendidas(self.brain)
        chave = (area.x(), area.y(), area.width(), area.height(), densidade, novas.tobytes(),
                 self.giro, self.inclina, self.zoom, *self.desvio, self.girando)
        if chave == self._chave:
            return
        self._chave = chave
        escala = min(area.width() / 2, area.height() / 2 * 1.15) * 0.93 * self.zoom
        centro = (area.center().x() + self.desvio[0], area.center().y() + self.desvio[1])
        plano, aumento, prof = projetar(self.pos, self.giro, self.inclina)
        self.xy = plano * escala + centro
        self.tamanho = self.raio * aumento ** 2 * self.zoom ** 0.5
        self.plano = np.clip(((1.0 - prof) / 2 * PLANOS).astype(int), 0, PLANOS - 1)      # 0 = o mais longe
        self.ordem = np.argsort(-prof)
        casca, _aumento, prof_casca = projetar(self.casca, self.giro, self.inclina)
        casca = casca * escala + centro

        self._fundo = QPixmap(max(1, round(area.width() * densidade)), max(1, round(area.height() * densidade)))
        self._fundo.setDevicePixelRatio(densidade)
        self._fundo.fill(Qt.transparent)
        p = QPainter(self._fundo)
        p.setRenderHint(QPainter.Antialiasing, not self.girando)
        p.translate(-area.x(), -area.y())
        def tinta(alfa):
            """O tom claro dos textos, com transparência."""
            return QColor(TEXTO.red(), TEXTO.green(), TEXTO.blue(), alfa)
        grao = 1.5 * self.zoom ** 0.5
        for perto in (False, True):
            p.setPen(Qt.NoPen)
            p.setBrush(tinta(95 if perto else 40))
            p.drawRects([QRectF(x, y, grao, grao) for x, y in casca[(prof_casca < 0) == perto].tolist()])
        plano_da_linha = (self.plano[self.linhas[:, 0]] + self.plano[self.linhas[:, 1]]) // 2
        pontas = np.concatenate([self.xy[self.linhas[:, 0]], self.xy[self.linhas[:, 1]]], 1).tolist()
        for fatia in range(PLANOS):
            p.setPen(QPen(tinta(12 + 7 * fatia), 0 if self.girando else 0.7))
            quais = np.nonzero(plano_da_linha == fatia)[0]
            p.drawLines([QLineF(*pontas[k]) for k in (quais[::3] if self.girando else quais)])
        p.setPen(QPen(tinta(110), 1.0))
        p.drawLines([QLineF(*self.xy[i], *self.xy[j]) for i, j in novas])
        self._pontos(p, np.zeros(self.brain.N, dtype=int), 0)
        p.end()

    def _pontos(self, p, tons, desde):
        """Os neurônios, cada um no seu tom de brilho; os abaixo de `desde` ficam de fora."""
        p.setPen(Qt.NoPen)
        for i in self.ordem[tons[self.ordem] >= desde]:         # de trás para a frente
            p.setOpacity(1.0 if tons[i] else 0.45 + 0.55 * self.plano[i] / (PLANOS - 1))
            p.setBrush(self.pinceis[int(self.brain.kind[i])][tons[i]])
            p.drawEllipse(QPointF(*self.xy[i]), self.tamanho[i], self.tamanho[i])
        p.setOpacity(1.0)

    def desenhar(self, painel, p, area):
        """Desenha a teia, os sinais, os neurônios e os nomes das populações ativas."""
        self._preparar(area, painel.devicePixelRatioF())
        p.save()
        p.setClipRect(area)                                 # aproximado, o cérebro passa da área
        p.drawPixmap(area.topLeft(), self._fundo)
        kind = self.brain.kind
        if len(self.fase):
            de, para = self.xy[self.sinais[:, 0]], self.xy[self.sinais[:, 1]]
            ponta = de + (para - de) * self.fase[:, None]
            cauda = de + (para - de) * np.maximum(0.0, self.fase - 0.22)[:, None]
            tipos = kind[self.sinais[:, 0]]
            for tipo, cor in self.cores.items():
                p.setPen(QPen(QColor(cor.red(), cor.green(), cor.blue(), 170), 1.2))
                p.drawLines([QLineF(*a, *b) for a, b in np.stack([cauda, ponta], 1)[tipos == tipo]])
        p.setPen(Qt.NoPen)
        for i in np.nonzero(self.brilho > 0.3)[0]:
            p.setBrush(self.halos[int(kind[i])])
            r = self.tamanho[i] * 2.0 + 2.5
            p.drawEllipse(QPointF(*self.xy[i]), r, r)
        tons = np.minimum(TONS - 1, (self.brilho * TONS).astype(int))
        self._pontos(p, tons, 1)                            # os em repouso já estão no fundo
        self._nomes(painel, p, area)
        p.restore()

    def _nomes(self, painel, p, area):
        """O nome das populações ativas, acima delas; se dois se cobririam, fica o da mais visível."""
        ocupado = []
        for k in np.argsort(-self.rotulo, kind="stable"):
            if self.rotulo[k] < 0.05:
                break
            pool = self.brain.pools[k]
            pontos = self.xy[pool["start"]:pool["start"] + pool["n"]]
            if not area.contains(QPointF(*pontos.mean(0))):
                continue                                    # aproximado, este grupo ficou fora da vista
            nome = nome_canal(pool["name"])
            fonte, medidas = painel._fonte(12, True)
            w = medidas.horizontalAdvance(nome) + 10
            x = min(max(pontos[:, 0].mean() - w / 2, area.left()), area.right() - w)
            caixa = QRectF(x, max(area.top(), pontos[:, 1].min() - 24), w, 17)
            if any(caixa.intersects(outra) for outra in ocupado):
                continue
            ocupado.append(caixa)
            p.setOpacity(float(self.rotulo[k]))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(CARTAO.red(), CARTAO.green(), CARTAO.blue(), 200))
            p.drawRoundedRect(caixa, 4, 4)
            painel._texto(p, caixa, nome, TEXTO, 12, forte=True, lado=Qt.AlignHCenter)
        p.setOpacity(1.0)
