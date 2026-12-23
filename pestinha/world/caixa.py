"""
CAIXA - a caixa de papelão em que o pet entra: só o desenho e o clique ("toc, toc").

Ela fica na frente dele. O que é "dentro" é só ilusão: o corpo desce e a caixa tapa (ver PetState.desvio).
"""

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QWidget

from ..body.pet import overlay_flags, set_no_activate

CAIXA_W, CAIXA_H = 170, 80      # a frente da caixa
ABA = 30                        # px que cada aba passa para o lado
PAPELAO, PAPELAO_ESCURO, FITA = QColor("#c99a5b"), QColor("#8d6636"), QColor("#e6cf9f")


class Caixa(QWidget):
    """A caixa, apoiada no chão."""

    batida = Signal()

    def __init__(self):
        """Nasce escondida e vazia."""
        super().__init__(None, overlay_flags())
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(CAIXA_W + ABA * 2, CAIXA_H + 26)
        self.vazia = True

    def showEvent(self, event):
        """Ao aparecer, não rouba o foco do programa que você está usando."""
        super().showEvent(event)
        set_no_activate(self)

    def por(self, x, chao):
        """Põe a caixa no chão, com o meio em x."""
        self.move(round(x - self.width() / 2), round(chao - self.height()))

    def encher(self, vazia):
        """Com ele dentro, o fundo escuro some: quem aparece é ele."""
        if vazia != self.vazia:
            self.vazia = vazia
            self.update()

    def mousePressEvent(self, event):
        """Um clique na caixa é bater na porta."""
        if event.button() == Qt.LeftButton:
            self.batida.emit()

    def paintEvent(self, _event):
        """A frente, as duas abas abertas e, vazia, o escuro de dentro."""
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        frente = QRectF(ABA, self.height() - CAIXA_H, CAIXA_W, CAIXA_H - 1)
        p.setPen(QPen(PAPELAO_ESCURO, 1.6))
        if self.vazia:
            p.setBrush(QColor("#5b4022"))
            p.drawPolygon(QPolygonF([frente.topLeft(), frente.topLeft() + QPointF(14, -16),
                                     frente.topRight() + QPointF(-14, -16), frente.topRight()]))
        p.setBrush(PAPELAO.lighter(112))
        for canto, lado in ((frente.topLeft(), -1), (frente.topRight(), 1)):
            p.drawPolygon(QPolygonF([canto, canto + QPointF(lado * ABA * 0.9, 16), canto + QPointF(lado * ABA * 0.9, 34),
                                     canto + QPointF(0, 20)]))
        p.setBrush(PAPELAO)
        p.drawRect(frente)
        p.setPen(Qt.NoPen)
        p.setBrush(FITA)
        p.drawRect(QRectF(frente.center().x() - 9, frente.top() + 1, 18, 26))
        p.setPen(PAPELAO_ESCURO)
        p.setFont(QFont("Segoe UI", 11, QFont.Bold))
        p.drawText(frente.adjusted(0, 26, 0, 0), Qt.AlignCenter, "FRÁGIL")
        p.end()
