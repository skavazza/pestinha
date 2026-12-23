"""
CONVERSA - a janela para falar com o pet e ensinar palavras a ele.

Você escreve, ele escuta com os neurônios de palavras (core/palavras.py), e o que acontecer logo depois ensina.
Os botões ensinam na hora; carinho, brincadeira e dispensa também contam.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea, QVBoxLayout, QWidget

from .. import config
from ..core.palavras import FALA_MAXIMA
from ..mind.motivos import LEMBRA
from .estilo import FOLHA
from .lembretes import dica

# (texto do botão, acontecimento de palavras.SENTIDO)
ENSINAR = (("Divertido", "brincadeira"), ("Gostoso", "carinho"), ("Chato", "dispensa"), ("Triste", "tristeza"))


class JanelaConversa(QDialog):
    """O campo de falar, os botões de ensinar e as palavras que ele já conhece."""

    def __init__(self, app):
        """`app` dá o nome do pet, `dizer(texto)` e `palavras`."""
        super().__init__()
        self.app = app
        self.setWindowTitle(f"{config.APP_NOME} · Falar com {app.nome}")
        self.setStyleSheet(FOLHA)
        self.setMinimumSize(440, 380)
        self.resize(500, 520)
        raiz = QVBoxLayout(self)
        raiz.setSpacing(12)
        raiz.setContentsMargins(18, 16, 18, 18)
        titulo = QLabel(f"Falar com {app.nome}")
        titulo.setObjectName("title")
        raiz.addWidget(titulo)
        linha = QHBoxLayout()
        self.texto = QLineEdit()
        self.texto.setMaxLength(FALA_MAXIMA)
        self.texto.setPlaceholderText("Escreva e aperte Enter")
        self.texto.setAccessibleName("O que dizer ao pet")
        linha.addWidget(self.texto, 1)
        falar = QPushButton("Falar")
        falar.setObjectName("start")
        falar.setDefault(True)
        falar.clicked.connect(self.falar)
        linha.addWidget(falar)
        raiz.addLayout(linha)
        com_ia = app.perms["entender_frases"]
        self.resposta = QLabel(f"{app.nome} entende o sentimento da frase com a IA local e aprende as palavras." if com_ia
                               else f"{app.nome} aprende o que cada palavra faz ele sentir. Para entender frases, ligue "
                                    "\"Entender frases com IA local\" nas Configurações.")
        self.resposta.setTextFormat(Qt.PlainText)
        self.resposta.setWordWrap(True)
        raiz.addWidget(self.resposta)
        raiz.addWidget(dica("Ensine com os botões, ou com carinho e brincadeira logo depois de falar. "
                            "Repita algumas vezes para ele não esquecer. Ele também atende \"vai dormir\", "
                            "\"vem brincar\" e \"vamos trabalhar\"."))
        linha = QHBoxLayout()
        self.botoes = []
        for rotulo, tipo in ENSINAR:
            botao = QPushButton(rotulo)
            botao.setAutoDefault(False)
            botao.setEnabled(False)
            botao.clicked.connect(lambda _=False, t=tipo: self.ensinar(t))
            linha.addWidget(botao, 1)
            self.botoes.append(botao)
        raiz.addLayout(linha)
        self.area = QScrollArea()
        self.area.setWidgetResizable(True)
        self.area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        raiz.addWidget(self.area, 1)
        self.tudo = QPushButton("Esquecer todas as palavras")
        self.tudo.setAutoDefault(False)
        self.tudo.clicked.connect(lambda: self._esquecer(None))
        raiz.addWidget(self.tudo)
        self._montar()
        self.texto.setFocus()

    def falar(self):
        """Diz ao pet o que está no campo."""
        if not self.texto.text().strip():
            return
        self.resposta.setText(self.app.dizer(self.texto.text()))
        ouviu = bool(self.app.palavras.fala)
        for botao in self.botoes:
            botao.setEnabled(ouviu)
        if ouviu or self.app.ouvido.pensando:
            self.texto.clear()
        self._montar()
        self.texto.setFocus()

    def mostrar(self, texto):
        """A IA terminou de ler a frase: conta o que ele entendeu e atualiza as palavras."""
        self.resposta.setText(texto)
        self._montar()

    def ensinar(self, tipo):
        """Liga o que você acabou de dizer a um sentimento. Uma vez por fala: repetir a palavra é que fixa."""
        ditas = ", ".join(self.app.palavras.fala)
        if self.app.palavras.aconteceu(tipo):
            self.resposta.setText(f"Aprendeu um pouco sobre: {ditas}.")
        else:
            self.resposta.setText("Ele já não está mais pensando nisso. Fale de novo e ensine em seguida.")
        for botao in self.botoes:
            botao.setEnabled(False)
        self._montar()
        self.texto.setFocus()

    def _esquecer(self, palavra):
        """Tira da memória dele uma palavra, ou todas, e grava."""
        self.app.palavras.esquecer(palavra)
        self.app.palavras.salvar()
        self._montar()

    def _montar(self):
        """Refaz a lista de palavras: as que já despertam algo primeiro, depois as que ele só ouviu."""
        palavras = self.app.palavras
        conhecidas = palavras.conhecidas()
        nomes = {p for p, _s, _f in conhecidas}
        linhas = [(p, f"lembra {LEMBRA[s]} ({min(1.0, f):.0%})") for p, s, f in conhecidas]
        linhas += [(p, "só ouviu") for p in reversed(palavras.vistas) if p not in nomes]
        conteudo = QWidget()
        conteudo.setObjectName("conteudo")
        coluna = QVBoxLayout(conteudo)
        coluna.setContentsMargins(0, 0, 8, 0)
        coluna.setSpacing(8)
        if not linhas:
            coluna.addWidget(dica("Ele ainda não conhece nenhuma palavra."))
        for palavra, texto in linhas:
            linha = QHBoxLayout()
            linha.addWidget(QLabel(palavra))
            linha.addWidget(dica(texto), 1)
            botao = QPushButton("Esquecer")
            botao.setAutoDefault(False)
            botao.setAccessibleName(f"Esquecer a palavra {palavra}")
            botao.clicked.connect(lambda _=False, p=palavra: self._esquecer(p))
            linha.addWidget(botao)
            coluna.addLayout(linha)
        coluna.addStretch(1)
        self.area.setWidget(conteudo)
        self.tudo.setVisible(bool(linhas))
