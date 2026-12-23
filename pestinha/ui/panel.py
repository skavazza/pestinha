"""
PANEL - medidor de protesto: quanto falta para ele entrar em greve.

Mostra a insatisfação atual numa barra com as marcas dos estágios, o que
falta para a greve (estágio 3) e uma estimativa de tempo, pela taxa atual
de raiva da rede. A estimativa é só uma leitura do momento: se você parar de
provocar, ela muda.
"""

import math

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen

from ..core.protesto import MAX_GRIEVANCE, STAGE_NAMES, STAGE_UP
from .estilo import SUAVE, TEXTO, PainelFlutuante

CALMO = QColor("#199e70")
ATENCAO = QColor("#fab219")
GREVE = QColor("#e5534b")


def fmt_time(seconds):
    """Formata um tempo em segundos para o painel, ou 'não está subindo' se não há tempo."""
    if seconds is None or math.isinf(seconds):
        return "não está subindo"
    if seconds < 60:
        return f"~{seconds:.0f} s"
    minutes = seconds / 60
    if minutes < 60:
        return f"~{minutes:.0f} min"
    return f"~{minutes / 60:.1f} h"


def eta_to_strike(grievance, anger_rate, prof):
    """Segundos até a greve, mantendo a raiva atual. None se já está na greve."""
    strike_at = prof.get("stage_up", STAGE_UP)[2]
    if grievance >= strike_at:
        return None
    rate = anger_rate / prof["grievance_up"] - 1.0 / prof["grievance_down"]
    if rate <= 0:
        return math.inf
    return (strike_at - grievance) / rate


class StrikePanel(PainelFlutuante):
    """Painel de protesto: mostra a insatisfação, o estágio e quanto tempo falta para a próxima subida."""
    def __init__(self, app, default_pos):
        """Cria o painel e um relógio para atualizar os números."""
        super().__init__(app, "greve", f"{app.nome} · Painel de protesto", (560, 330), (460, 300), default_pos)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(250)

    def paintEvent(self, _event):
        """Desenha o estágio, a barra de insatisfação e o que falta para a greve."""
        app = self.app
        pr = app.protest
        niveis = app.prof.get("stage_up", STAGE_UP)
        greve_em = niveis[2]
        em_greve = pr.stage >= 3
        cor = CALMO if pr.grievance < greve_em else ATENCAO if pr.grievance < niveis[3] else GREVE
        if em_greve:
            cor = GREVE

        p = QPainter(self)
        area = self._moldura(p)
        self._texto(p, QRectF(area.left() + 4, area.top(), area.width() - 130, 26), self.windowTitle(),
                    TEXTO, 15, forte=True)
        self._texto(p, QRectF(area.right() - 124, area.top(), 120, 26), f"revoluções: {pr.revolutions}",
                    SUAVE, 11, lado=Qt.AlignRight)
        area.setTop(area.top() + 34)
        rodape_h = 82
        dentro = self._cartao(p, area.adjusted(0, 0, 0, -rodape_h - 10), "Insatisfação", f"{pr.grievance:.2f}")

        # estágio atual, com a cor numa bolinha ao lado do nome, e quanto do caminho até a greve já foi
        linha = QRectF(dentro.left(), dentro.top(), dentro.width(), 32)
        p.setPen(Qt.NoPen)
        p.setBrush(cor)
        p.drawEllipse(QPointF(linha.left() + 6, linha.center().y() + 1), 5, 5)
        self._texto(p, linha.adjusted(20, 0, -190, 0), STAGE_NAMES[pr.stage].capitalize(), TEXTO, 21, forte=True)
        falta = "greve ativa" if em_greve else f"{min(100.0, 100.0 * pr.grievance / greve_em):.0f}% do caminho até a greve"
        self._texto(p, QRectF(linha.right() - 190, linha.top(), 190, 32), falta, TEXTO, 13, lado=Qt.AlignRight)

        # barra com a marca de cada estágio
        y = (linha.bottom() + dentro.bottom() - 26) / 2
        self._barra(p, dentro.left(), y - 5, dentro.width(), pr.grievance / MAX_GRIEVANCE, cor, 10.0)
        for nivel, nome in zip(niveis, ("reclamação", "manifestação", "greve", "revolução")):
            x = dentro.left() + dentro.width() * nivel / MAX_GRIEVANCE
            principal = nivel == greve_em
            p.setPen(QPen(TEXTO if principal else SUAVE, 2 if principal else 1))
            p.drawLine(QPointF(x, y - 10), QPointF(x, y + 10))
            rx = max(dentro.left(), min(dentro.right() - 90, x - 45))
            lado = Qt.AlignRight if rx < x - 45 else Qt.AlignLeft if rx > x - 45 else Qt.AlignHCenter
            tinta = TEXTO if principal else SUAVE
            self._texto(p, QRectF(rx, y + 13, 90, 14), nome, tinta, 11, forte=principal, lado=lado)
            self._texto(p, QRectF(rx, y + 27, 90, 14), f"{nivel:.2f}", tinta, 11, lado=lado)

        # estimativa com a raiva atual
        raiva = app.behavior.tone.r["ANGRY"] + 0.5 * app.behavior.tone.r["SAD"]
        tempo = "em greve" if em_greve else fmt_time(eta_to_strike(pr.grievance, raiva, app.prof))
        dentro = self._cartao(p, QRectF(area.left(), area.bottom() - rodape_h, area.width(), rodape_h),
                              "Tempo até a greve", tempo)
        self._texto(p, QRectF(dentro.left(), dentro.top() - 2, dentro.width(), 18),
                    f"raiva da rede agora: {raiva:.2f}", SUAVE, 11)
        self._texto(p, QRectF(dentro.left(), dentro.top() + 17, dentro.width(), 18),
                    "sobe com dispensas, arremessos e batidas; cai com carinho e com o tempo", SUAVE, 11)
        p.end()
