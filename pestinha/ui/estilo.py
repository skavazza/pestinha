"""
ESTILO - as cores e as peças de desenho dos painéis flutuantes (monitor neural e painel de protesto).

Um painel novo herda de PainelFlutuante e já nasce com a moldura, os cartões,
os textos e as barras iguais aos dos outros.
"""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPen

from ..world.arrastavel import FloatingWidget

FUNDO = QColor("#0e1115")
CARTAO = QColor("#171b21")
BORDA = QColor("#252b34")
TRILHO = QColor("#262d37")
TEXTO = QColor("#e8ecf1")
SUAVE = QColor("#97a1ae")
APAGADO = QColor("#606a77")


class PainelFlutuante(FloatingWidget):
    """Janela flutuante com o visual comum dos painéis."""
    def __init__(self, app, key, title, size, minimum, default_pos):
        """Cria a janela com fundo transparente, para os cantos ficarem arredondados."""
        super().__init__(app, key, title, size, minimum, default_pos)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self._fontes = {}               # (tamanho, forte) -> (fonte, medidas)
        self._cortados = {}             # texto já ajustado à largura, para não medir de novo a cada quadro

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
