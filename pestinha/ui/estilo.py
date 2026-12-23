"""
ESTILO - o visual comum das janelas: cores, peças de desenho dos painéis e folha de estilo das configurações.

Um painel novo herda de PainelFlutuante e já nasce com a moldura, os cartões,
os textos e as barras iguais aos dos outros. Uma janela comum usa FOLHA e, para
ligar e desligar coisas, Interruptor.
"""

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton, QCheckBox, QComboBox, QSlider

from ..world.arrastavel import FloatingWidget

FUNDO = QColor("#0e1115")
CARTAO = QColor("#171b21")
BORDA = QColor("#252b34")
TRILHO = QColor("#262d37")
TEXTO = QColor("#e8ecf1")
SUAVE = QColor("#97a1ae")
APAGADO = QColor("#606a77")
LIGADO = QColor("#3987e5")

# Janelas com botões e listas (configurações e apresentação).
FOLHA = f"""
QDialog, QScrollArea, QWidget#conteudo, QWidget#qt_scrollarea_viewport {{ background: {FUNDO.name()}; border: none; }}
QLabel {{ color: {TEXTO.name()}; font-size: 13px; }}
QLabel#title {{ font-size: 22px; font-weight: 600; }}
QLabel#hint {{ color: {SUAVE.name()}; font-size: 12px; }}
QLabel#hint:disabled {{ color: {APAGADO.name()}; }}
QGroupBox {{ background: {CARTAO.name()}; color: {TEXTO.name()}; font-size: 14px; font-weight: 600;
             border: 1px solid {BORDA.name()}; border-radius: 10px; padding: 36px 6px 6px 6px; }}
QGroupBox::title {{ subcontrol-origin: border; subcontrol-position: top left; left: 15px; top: 12px; }}
QCheckBox {{ color: {TEXTO.name()}; font-size: 13px; font-weight: 400; }}
QCheckBox:disabled {{ color: {APAGADO.name()}; }}
QComboBox {{ background: {TRILHO.name()}; color: {TEXTO.name()}; border: 1px solid {BORDA.name()};
             border-radius: 6px; padding: 5px 10px; font-size: 13px; font-weight: 400; }}
QLineEdit, QTimeEdit {{ background: {TRILHO.name()}; color: {TEXTO.name()}; border: 1px solid {BORDA.name()};
             border-radius: 6px; padding: 6px 10px; font-size: 13px; font-weight: 400;
             selection-background-color: #2563b8; selection-color: white; }}
QLineEdit:hover, QLineEdit:focus, QTimeEdit:hover, QTimeEdit:focus {{ border-color: {LIGADO.name()}; }}
QTimeEdit QLineEdit {{ background: transparent; border: none; padding: 0 0 0 10px; }}
QTimeEdit::up-button, QTimeEdit::down-button {{ width: 0; border: none; }}
QComboBox::drop-down {{ border: none; width: 26px; }}
QComboBox:hover, QComboBox:focus {{ border-color: {LIGADO.name()}; }}
QComboBox:disabled, QLabel:disabled {{ color: {APAGADO.name()}; }}
QComboBox QAbstractItemView {{ background: {CARTAO.name()}; color: {TEXTO.name()}; border: 1px solid {BORDA.name()};
                               selection-background-color: #2563b8; selection-color: white; outline: none; }}
QPushButton {{ background: {TRILHO.name()}; color: {TEXTO.name()}; border: 1px solid #353e4a;
               border-radius: 7px; padding: 7px 16px; font-size: 13px; font-weight: 400; }}
QPushButton:hover, QPushButton:focus {{ border-color: {LIGADO.name()}; }}
QPushButton:disabled {{ color: {APAGADO.name()}; }}
QPushButton#start {{ background: #2563b8; border-color: #2563b8; color: white; font-weight: 600; }}
QPushButton#start:hover, QPushButton#start:focus {{ background: #2f74d0; border-color: {TEXTO.name()}; }}
QPushButton#start:disabled {{ background: {TRILHO.name()}; border-color: {BORDA.name()}; color: {APAGADO.name()}; }}
QPushButton#perigo {{ background: transparent; border-color: #6b3436; color: #f08a86; }}
QPushButton#perigo:hover, QPushButton#perigo:focus {{ background: #3a2023; border-color: #e5534b; }}
QSlider::groove:horizontal {{ background: {TRILHO.name()}; height: 4px; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: {LIGADO.name()}; border: 2px solid {LIGADO.name()}; width: 14px; height: 14px;
                              margin: -7px 0; border-radius: 9px; }}
QSlider::handle:horizontal:hover {{ background: #5a9dee; }}
QSlider::handle:horizontal:focus {{ border-color: {TEXTO.name()}; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 0; }}
QScrollBar::handle:vertical {{ background: #353e4a; border-radius: 4px; min-height: 40px; margin: 0 1px; }}
QScrollBar::handle:vertical:hover {{ background: {APAGADO.name()}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
"""


class Interruptor(QCheckBox):
    """Uma caixa de marcar com cara de interruptor: o texto à esquerda, a chave à direita, a linha toda clicável."""
    CHAVE_W, CHAVE_H = 36, 20

    def sizeHint(self):
        """O texto, um respiro e a chave."""
        texto = self.fontMetrics().horizontalAdvance(self.text())
        return QSize(texto + 16 + self.CHAVE_W + 4, max(self.fontMetrics().height(), self.CHAVE_H) + 8)

    def minimumSizeHint(self):
        """Não encolhe a ponto de cortar o texto."""
        return self.sizeHint()

    def hitButton(self, ponto):
        """Clicar em qualquer ponto da linha liga ou desliga."""
        return self.rect().contains(ponto)

    def enterEvent(self, event):
        """Redesenha para destacar a chave sob o mouse."""
        super().enterEvent(event)
        self.update()

    def leaveEvent(self, event):
        """Redesenha sem o destaque."""
        super().leaveEvent(event)
        self.update()

    def paintEvent(self, _event):
        """Desenha o texto e a chave; o foco do teclado ganha um contorno claro."""
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        ativo, ligado = self.isEnabled(), self.isChecked()
        p.setPen(TEXTO if ativo else APAGADO)
        p.drawText(self.rect().adjusted(0, 0, -self.CHAVE_W - 12, 0), Qt.AlignLeft | Qt.AlignVCenter, self.text())

        chave = QRectF(self.width() - self.CHAVE_W - 2, (self.height() - self.CHAVE_H) / 2, self.CHAVE_W, self.CHAVE_H)
        fundo = LIGADO if ligado else TRILHO
        if not ativo:
            p.setOpacity(0.4)
        elif self.underMouse():
            fundo = fundo.lighter(115)
        contorno = TEXTO if self.hasFocus() else fundo if ligado else APAGADO
        p.setPen(QPen(contorno, 2 if self.hasFocus() else 1))
        p.setBrush(fundo)
        p.drawRoundedRect(chave, self.CHAVE_H / 2, self.CHAVE_H / 2)
        raio = self.CHAVE_H / 2 - 4
        x = chave.right() - raio - 4 if ligado else chave.left() + raio + 4
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("white") if ligado else SUAVE)
        p.drawEllipse(QPointF(x, chave.center().y()), raio, raio)


class Deslizante(QSlider):
    """Controle de poucos passos, com um risco em cada um. A roda do mouse rola a janela em vez de mudar o valor."""
    def __init__(self, maximo):
        """Vai de -maximo a maximo, com o meio marcado."""
        super().__init__(Qt.Horizontal)
        self.setRange(-maximo, maximo)
        self.setPageStep(1)
        self.setMinimumHeight(26)

    def wheelEvent(self, event):
        """Deixa a rolagem para a janela."""
        event.ignore()

    def paintEvent(self, event):
        """Desenha os riscos atrás do controle."""
        p = QPainter(self)
        passos = self.maximum() - self.minimum()
        for i in range(passos + 1):
            x = 9 + (self.width() - 18) * i / passos
            meia = 6 if i * 2 == passos else 4
            p.setPen(QPen(SUAVE if i * 2 == passos else APAGADO, 1))
            p.drawLine(QPointF(x, self.height() / 2 - meia), QPointF(x, self.height() / 2 + meia))
        p.end()
        super().paintEvent(event)


class Lista(QComboBox):
    """Lista de escolha com a seta desenhada aqui (a folha de estilo tira a do sistema)."""
    def paintEvent(self, event):
        """Desenha a lista e, por cima, a seta."""
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(SUAVE if self.isEnabled() else APAGADO, 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        x, y = self.width() - 16, self.height() / 2
        p.drawPolyline([QPointF(x - 4, y - 2), QPointF(x, y + 2), QPointF(x + 4, y - 2)])


class BotaoFechar(QAbstractButton):
    """O X do canto superior direito dos painéis."""
    LADO = 26

    def __init__(self, painel):
        """Nasce dentro do painel, sem pegar o foco do teclado."""
        super().__init__(painel)
        self.setFixedSize(self.LADO, self.LADO)
        self.setFocusPolicy(Qt.NoFocus)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("Fechar")
        self.setAccessibleName("Fechar")

    def enterEvent(self, event):
        """O mouse chegou: acende."""
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        """O mouse saiu: apaga."""
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, _event):
        """Um X discreto, com fundo vermelho sob o mouse."""
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        aceso = self.underMouse()
        if aceso:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#a32a24" if self.isDown() else "#c93c37"))
            p.drawRoundedRect(QRectF(self.rect()), 7, 7)
        p.setPen(QPen(TEXTO if aceso else SUAVE, 1.7, Qt.SolidLine, Qt.RoundCap))
        c, r = QPointF(self.width() / 2, self.height() / 2), 4.5
        p.drawLine(c + QPointF(-r, -r), c + QPointF(r, r))
        p.drawLine(c + QPointF(-r, r), c + QPointF(r, -r))
        p.end()


class PainelFlutuante(FloatingWidget):
    """Janela flutuante com o visual comum dos painéis."""
    def __init__(self, app, key, title, size, minimum, default_pos):
        """Cria a janela com fundo transparente, para os cantos ficarem arredondados."""
        super().__init__(app, key, title, size, minimum, default_pos)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.fechar = BotaoFechar(self)
        self.fechar.clicked.connect(lambda: app.floats.close(key))
        self._fontes = {}               # (tamanho, forte) -> (fonte, medidas)
        self._cortados = {}             # texto já ajustado à largura, para não medir de novo a cada quadro

    def resizeEvent(self, event):
        """O X acompanha o canto."""
        super().resizeEvent(event)
        self.fechar.move(self.width() - self.fechar.width() - 10, 10)

    def _moldura(self, p):
        """O fundo arredondado do painel; devolve a área livre dentro dele."""
        p.setRenderHint(QPainter.Antialiasing)
        tudo = QRectF(self.rect())
        p.setPen(QPen(BORDA, 1))
        p.setBrush(FUNDO)
        p.drawRoundedRect(tudo.adjusted(0.5, 0.5, -0.5, -0.5), 14, 14)
        return tudo.adjusted(14, 10, -14, -14)

    def _fonte(self, tamanho, forte=False):
        """A fonte do sistema, em pixels, com as medidas dela."""
        if (tamanho, forte) not in self._fontes:
            fonte = QFont(self.font())
            fonte.setPixelSize(tamanho)
            if forte:
                fonte.setWeight(QFont.DemiBold)
            self._fontes[tamanho, forte] = fonte, QFontMetricsF(fonte)
        return self._fontes[tamanho, forte]

    def _texto(self, p, area, texto, cor=TEXTO, tamanho=12, forte=False, lado=Qt.AlignLeft):
        """Uma linha de texto na área; se não couber, termina em reticências."""
        fonte, medidas = self._fonte(tamanho, forte)
        chave = (texto, tamanho, forte, int(area.width()))
        if chave not in self._cortados:
            if len(self._cortados) > 2000:                  # os números mudam sempre: não deixa crescer sem fim
                self._cortados.clear()
            self._cortados[chave] = medidas.elidedText(texto, Qt.ElideRight, area.width())
        p.setFont(fonte)
        p.setPen(cor)
        p.drawText(area, lado | Qt.AlignVCenter | Qt.TextDontClip, self._cortados[chave])

    def _cartao(self, p, area, titulo, detalhe=""):
        """Fundo de uma seção com o título; devolve a área livre dentro dela."""
        p.setPen(QPen(BORDA, 1))
        p.setBrush(CARTAO)
        p.drawRoundedRect(area, 10, 10)
        dentro = area.adjusted(14, 8, -14, -8)
        cabeca = QRectF(dentro.left(), dentro.top(), dentro.width(), 18)
        self._texto(p, cabeca, titulo, TEXTO, 13, forte=True)
        if detalhe:
            self._texto(p, cabeca, detalhe, SUAVE, 11, lado=Qt.AlignRight)
        return dentro.adjusted(0, 24, 0, 0)

    def _barra(self, p, x, y, w, valor, cor, h=4.0):
        """Barra de 0 a 1 com as pontas redondas."""
        p.setPen(Qt.NoPen)
        p.setBrush(TRILHO)
        p.drawRoundedRect(QRectF(x, y, w, h), h / 2, h / 2)
        cheio = w * max(0.0, min(1.0, valor))
        if cheio >= 1.0:
            p.setBrush(cor)
            p.drawRoundedRect(QRectF(x, y, max(h, cheio), h), h / 2, h / 2)
