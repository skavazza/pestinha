"""
PAINEL DE SENTIMENTOS - a raiva e a tristeza que ele acumulou, o que pesa agora, o que acalma e a última hora.

    raiva, tristeza   o estágio, uma barra com as marcas dos estágios e em quanto tempo chegaria ao próximo
    pesando agora     os sentidos que mais alimentam a frustração e o desânimo, lidos da rede
    para acalmar      quanto carinho ou quanto sossego faltam para ele voltar à paz
    última hora       as duas linhas no tempo e o momento em que mais subiu

Só mostra: nada aqui muda o pet. As contas estão em core/sentimentos.py, e os estágios em core/protesto.py.
"""

import math
import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen

from ..core.protesto import HYSTERESIS, MAX_GRIEVANCE, MAX_STAGE, STAGE_NAMES
from ..core.sentimentos import HORA_S, ate_acalmar, ate_subir, pesando
from ..mind.motivos import CAUSAS
from .estilo import BORDA, SUAVE, TEXTO, PainelFlutuante

COR = {"raiva": QColor("#e5534b"), "tristeza": QColor("#3987e5")}
ESTAGIOS = {"raiva": STAGE_NAMES, "tristeza": {0: "em paz", 1: "saudade", 2: "chorando", 3: "abandonado"}}


def duracao(segundos):
    """Um tempo em palavras: '8 s', '12 min' ou '1,5 h'."""
    if segundos < 60:
        return f"{max(1, math.ceil(segundos))} s"
    if segundos < 3570:
        return f"{segundos / 60:.0f} min"
    return f"{segundos / 3600:.1f} h".replace(".", ",").replace(",0 h", " h")


def para_onde_vai(pr, nomes, limiares, forca, regras):
    """A frase do canto: em quanto tempo ele chega ao próximo estágio se nada mudar."""
    if pr.stage >= MAX_STAGE[pr.kind]:
        return "no último estágio"
    falta = ate_subir(pr.grievance, limiares[pr.stage], forca, regras["grievance_up"], regras["grievance_down"])
    if falta is None:
        return f"entrando em {nomes[pr.stage + 1]}"
    if math.isinf(falta):
        return "não está subindo"
    return f"{nomes[pr.stage + 1]} em uns {duracao(falta)}, se continuar assim"


def como_acalmar(medidores, carinho):
    """O que leva à paz o sentimento em que ele está pior. `carinho`: a pessoa permite carinho."""
    fora = [(pr, regras) for pr, regras in medidores if pr.stage]
    if not fora:
        return "Está em paz: não há nada para acalmar."
    tempos = [ate_acalmar(pr.grievance, regras["stage_up"], regras.get("stage_hyst", HYSTERESIS), regras["grievance_down"])
              for pr, regras in fora]
    sossego = f"uns {duracao(max(t for _c, t in tempos))} sem provocação"
    if not carinho:
        return f"Volta à paz com {sossego}."
    return f"Volta à paz com uns {duracao(max(c for c, _t in tempos))} de carinho, ou {sossego}."


class PainelSentimentos(PainelFlutuante):
    """Mostra raiva e tristeza, o que as alimenta, o que acalma e como foi a última hora."""
    def __init__(self, app, default_pos):
        """Cria o painel e um relógio para atualizar os números."""
        super().__init__(app, "greve", f"{app.nome} · Painel de sentimentos", (580, 610), (480, 540), default_pos)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(250)

    def paintEvent(self, _event):
        """Desenha os quatro cartões, de cima para baixo."""
        app = self.app
        p = QPainter(self)
        area = self._moldura(p)
        self._texto(p, QRectF(area.left() + 4, area.top(), area.width() - 166, 26), self.windowTitle(),
                    TEXTO, 15, forte=True)
        self._texto(p, QRectF(area.right() - 160, area.top(), 120, 26), f"revoluções: {app.protest.revolutions}",
                    SUAVE, 11, lado=Qt.AlignRight)
        x, y, w, vao = area.left(), area.top() + 34, area.width(), 10
        for ctl in (app.protest_ctl, app.sad_ctl):
            self._medidor(p, QRectF(x, y, w, 104), ctl)
            y += 104 + vao
        self._pesando(p, QRectF(x, y, w, 118))
        y += 118 + vao
        self._ultima_hora(p, QRectF(x, y, w, area.bottom() - y))
        p.end()

    def _medidor(self, p, area, ctl):
        """Um sentimento: o estágio, para onde vai e a barra com as marcas."""
        pr, regras = ctl.protest, ctl.regras(self.app.prof)
        cor, nomes, limiares = COR[pr.kind], ESTAGIOS[pr.kind], regras["stage_up"]
        dentro = self._cartao(p, area, pr.kind.capitalize(), para_onde_vai(pr, nomes, limiares, ctl.forca, regras))
        linha = QRectF(dentro.left(), dentro.top() - 2, dentro.width(), 26)
        p.setPen(Qt.NoPen)
        p.setBrush(cor)
        p.drawEllipse(QPointF(linha.left() + 6, linha.center().y() + 1), 5, 5)
        self._texto(p, linha.adjusted(20, 0, -90, 0), nomes[pr.stage].capitalize(), TEXTO, 19, forte=True)
        self._texto(p, linha, f"{pr.grievance:.2f}", TEXTO, 13, lado=Qt.AlignRight)

        y = linha.bottom() + 14
        self._barra(p, dentro.left(), y - 4, dentro.width(), pr.grievance / MAX_GRIEVANCE, cor, 8.0)
        for estagio, nivel in enumerate(limiares[:MAX_STAGE[pr.kind]], start=1):
            marca = dentro.left() + dentro.width() * min(1.0, nivel / MAX_GRIEVANCE)
            passou = pr.stage >= estagio
            p.setPen(QPen(TEXTO if passou else SUAVE, 1))
            p.drawLine(QPointF(marca, y - 8), QPointF(marca, y + 8))
            rx = max(dentro.left(), min(dentro.right() - 90, marca - 45))
            lado = Qt.AlignRight if rx < marca - 45 else Qt.AlignLeft if rx > marca - 45 else Qt.AlignHCenter
            self._texto(p, QRectF(rx, y + 11, 90, 14), nomes[estagio], TEXTO if passou else SUAVE, 11,
                        forte=estagio == pr.stage, lado=lado)

    def _pesando(self, p, area):
        """O que alimenta a raiva e a tristeza neste momento, e o que as acalma."""
        app = self.app
        dentro = self._cartao(p, area, "O que está pesando agora")
        achados = [] if app.sonhos.cena is not None else pesando(app.brain)
        for k, (sentido, sentimento, forca) in enumerate(achados):
            y = dentro.top() + 18 * k
            self._barra(p, dentro.left(), y + 7, 60, forca, COR[sentimento])
            self._texto(p, QRectF(dentro.left() + 72, y, dentro.width() - 150, 18), CAUSAS[sentido], TEXTO, 12)
            self._texto(p, QRectF(dentro.right() - 76, y, 76, 18), sentimento, SUAVE, 11, lado=Qt.AlignRight)
        if not achados:
            nada = "Está sonhando." if app.sonhos.cena is not None else "Nada em especial."
            self._texto(p, QRectF(dentro.left(), dentro.top(), dentro.width(), 18), nada, SUAVE, 12)
        medidores = [(ctl.protest, ctl.regras(app.prof)) for ctl in (app.protest_ctl, app.sad_ctl)]
        self._texto(p, QRectF(dentro.left(), dentro.bottom() - 17, dentro.width(), 18),
                    como_acalmar(medidores, app.perms["carinho"]), TEXTO, 12)

    def _ultima_hora(self, p, area):
        """As duas linhas na última hora e, embaixo, quando e por que mais subiu."""
        agora, hora = time.monotonic(), self.app.ultima_hora
        dentro = self._cartao(p, area, "Última hora")
        x = dentro.right()
        for sentimento in ("tristeza", "raiva"):
            largura = self._fonte(11)[1].horizontalAdvance(sentimento) + 2
            x -= largura
            self._texto(p, QRectF(x, dentro.top() - 24, largura, 18), sentimento, SUAVE, 11)
            p.setPen(QPen(COR[sentimento], 2))
            p.drawLine(QPointF(x - 17, dentro.top() - 14), QPointF(x - 5, dentro.top() - 14))
            x -= 30
        grafico = dentro.adjusted(0, 2, 0, -38)
        for nivel in (0.0, 0.5, 1.0):
            y = grafico.bottom() - grafico.height() * nivel
            p.setPen(QPen(BORDA, 1))
            p.drawLine(QPointF(grafico.left(), y), QPointF(grafico.right(), y))
        for texto, lado in (("há 1 h", Qt.AlignLeft), ("há 30 min", Qt.AlignHCenter), ("agora", Qt.AlignRight)):
            self._texto(p, QRectF(grafico.left(), grafico.bottom() + 3, grafico.width(), 14), texto, SUAVE, 11, lado=lado)
        for trecho in hora.trechos(agora):
            for i, sentimento in ((2, "tristeza"), (1, "raiva")):
                p.setPen(QPen(COR[sentimento], 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                pontos = [QPointF(grafico.right() - grafico.width() * (agora - ponto[0]) / HORA_S,
                                  grafico.bottom() - grafico.height() * min(1.0, ponto[i] / MAX_GRIEVANCE)) for ponto in trecho]
                p.drawPolyline(pontos) if len(pontos) > 1 else p.drawPoint(pontos[0])
        pior = hora.maior_subida(agora)
        frase = "Nada fez a raiva ou a tristeza subirem."
        if pior:
            quando, sentimento, sentido = pior
            horas = time.strftime("%H:%M", time.localtime(time.time() - (agora - quando)))
            frase = f"A {sentimento} subiu mais às {horas}" + (f": {CAUSAS[sentido]}." if sentido else ".")
        self._texto(p, QRectF(dentro.left(), dentro.bottom() - 16, dentro.width(), 18), frase, TEXTO, 12)
