"""
OBJETOS - os post-its, memes e fotos que o pet traz, como janelas na tela.

Só desenho e clique. Quem decide criar, largar e remover fica em mischief.py.
"""

import random
import time

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPixmap
from PySide6.QtWidgets import QWidget

from ..body.pet import overlay_flags, set_no_activate
from ..ajustes import GRAVIDADE as GRAVITY

NOTE_SIZE = (180, 150)


class Thing(QWidget):
    """Objeto genérico na tela (post-it, meme ou foto): uma janela sem moldura que pode ser clicada, arrastada e cai."""
    clicked = Signal(object)
    aviso = None                # só nos avisos que a pessoa pediu: qual deles é (ver AvisoThing)

    def __init__(self, w, h):
        """Cria a janela do objeto com o tamanho `w` x `h`, transparente e sem foco."""
        super().__init__(None, overlay_flags())
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(w, h)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("clique para fechar")
        self.born = time.monotonic()
        self.x = self.y = 0.0     # centro
        self.vy = 0.0
        self.carried = False
        self.resting = True
        self.tilt = random.uniform(-6.0, 6.0)

    def showEvent(self, event):
        """Ao aparecer, o objeto não rouba o foco do programa que você está usando."""
        super().showEvent(event)
        set_no_activate(self)

    def place(self, x, y):
        """Põe o objeto com o centro em (x, y)."""
        self.x, self.y = x, y
        self.move(int(x - self.width() / 2), int(y - self.height() / 2))

    def mousePressEvent(self, event):
        """Clique no objeto: avisa o app (ele conta como 'você viu')."""
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self)

    def fall(self, dt, floor):
        """Física simples: o objeto cai até `floor` (o chão do pet), se não estiver sendo carregado."""
        if self.carried or self.resting:
            return
        self.vy += GRAVITY * dt
        y = self.y + self.vy * dt
        if y + self.height() / 2 >= floor:
            y = floor - self.height() / 2
            self.vy = -self.vy * 0.25 if self.vy > 300 else 0.0
            self.resting = self.vy == 0.0
        self.place(self.x, y)


class ImageThing(Thing):
    """Objeto com uma imagem (meme ou foto), reduzida para caber no tamanho máximo."""
    def __init__(self, path, max_side):
        """Carrega a imagem; se o arquivo estiver corrompido, `valida` fica falso e ele não aparece."""
        pix = QPixmap(str(path))
        self.valida = not pix.isNull()           # arquivo corrompido ou formato não suportado
        if pix.isNull():
            pix = QPixmap(10, 10)
            pix.fill(Qt.transparent)
        self.pix = pix.scaled(max_side, max_side, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        pad = 16
        super().__init__(self.pix.width() + pad, self.pix.height() + pad)

    def paintEvent(self, _event):
        """Desenha a imagem suavizada."""
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.translate(self.width() / 2, self.height() / 2)
        p.rotate(self.tilt * 0.5)
        p.drawPixmap(-self.pix.width() // 2, -self.pix.height() // 2, self.pix)
        p.end()


class NoteThing(Thing):
    """Post-it com uma frase, num papel amarelo."""
    def __init__(self, text, small=False):
        """Monta o post-it com o texto; `small` é o tamanho de canto (bilhete de revolta)."""
        w, h = NOTE_SIZE
        if small:
            w, h = int(w * 0.75), int(h * 0.75)
        super().__init__(w + 20, h + 20)
        self.text = text
        self.small = small
        self.note_w, self.note_h = w, h

    def paintEvent(self, _event):
        """Desenha o papel e o texto do post-it."""
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(self.width() / 2, self.height() / 2)
        p.rotate(self.tilt)
        rect = QRectF(-self.note_w / 2, -self.note_h / 2, self.note_w, self.note_h)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 50))
        p.drawRect(rect.translated(3, 4))
        p.setBrush(QColor("#ffe97a"))
        p.drawRect(rect)
        p.setBrush(QColor("#f5d84f"))
        p.drawRect(QRectF(rect.left(), rect.top(), rect.width(), 14))
        p.setPen(QColor("#3a3320"))
        p.setFont(QFont("Segoe Print", 9 if self.small else 11))
        p.drawText(rect.adjusted(10, 18, -10, -8), Qt.AlignCenter | Qt.TextWordWrap, self.text)
        p.end()


class AvisoThing(Thing):
    """Post-it azul de um aviso que a pessoa pediu (lembrete, foco ou pausa). Não é travessura: ver lembretes_ctl.py."""
    LARGURA, ALTURA, FAIXA = 210, 160, 28
    ALINHAMENTO = Qt.AlignCenter

    def __init__(self, titulo, texto, aviso):
        """`aviso` identifica o aviso, para ele sair da agenda quando a pessoa clicar."""
        super().__init__(self.LARGURA + 24, self.ALTURA + 24)
        self.titulo, self.texto, self.aviso = titulo, texto, aviso
        self.tilt = random.uniform(-3.0, 3.0)
        self.setToolTip("clique quando tiver visto")

    def _fonte_que_cabe(self, area):
        """A maior letra em que o texto cabe inteiro; uma palavra comprida demais é quebrada no meio."""
        for tamanho in range(13, 6, -1):
            fonte = QFont("Segoe Print", tamanho)
            caixa = QFontMetricsF(fonte).boundingRect(area, self.ALINHAMENTO | Qt.TextWordWrap, self.texto)
            if caixa.width() <= area.width() and caixa.height() <= area.height():
                return fonte, Qt.TextWordWrap
        return QFont("Segoe Print", 8), Qt.TextWrapAnywhere

    def paintEvent(self, _event):
        """Desenha o papel, a faixa com o título e o texto da pessoa."""
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(self.width() / 2, self.height() / 2)
        p.rotate(self.tilt)
        papel = QRectF(-self.LARGURA / 2, -self.ALTURA / 2, self.LARGURA, self.ALTURA)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 50))
        p.drawRect(papel.translated(3, 4))
        p.setBrush(QColor("#cfe6ff"))
        p.drawRect(papel)
        faixa = QRectF(papel.left(), papel.top(), papel.width(), self.FAIXA)
        p.setBrush(QColor("#2563b8"))
        p.drawRect(faixa)
        p.setPen(QColor("white"))
        p.setFont(QFont("Segoe UI", 10, QFont.DemiBold))
        p.drawText(faixa.adjusted(10, 0, -10, 0), Qt.AlignLeft | Qt.AlignVCenter, self.titulo)
        area = papel.adjusted(10, self.FAIXA + 6, -10, -8)
        fonte, quebra = self._fonte_que_cabe(area)
        p.setPen(QColor("#12263f"))
        p.setFont(fonte)
        p.drawText(area, self.ALINHAMENTO | quebra, self.texto)
        p.end()
