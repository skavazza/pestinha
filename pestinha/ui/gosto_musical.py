"""
GOSTO MUSICAL - a janela com o que o pet sabe das músicas de que você gosta.

Mostra os artistas ouvidos, deixa você dizer o estilo de cada um (o que não está na lista ele não adivinha) e esquecer
um ou todos.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from .. import config
from ..core.musica import ESTILOS, resumo_musical
from .estilo import FOLHA, Lista
from .lembretes import dica

SEM_ESTILO = "Qual é o estilo?"


class JanelaGostoMusical(QDialog):
    """O resumo e a lista de artistas, dos mais queridos aos menos."""

    def __init__(self, app):
        """`app` dá o nome do pet e `gosto_musical`."""
        super().__init__()
        self.app = app
        self.setWindowTitle(f"{config.APP_NOME} · Gosto musical")
        self.setStyleSheet(FOLHA)
        self.setMinimumSize(480, 380)
        self.resize(540, 520)
        raiz = QVBoxLayout(self)
        raiz.setSpacing(12)
        raiz.setContentsMargins(18, 16, 18, 18)
        titulo = QLabel("Seu gosto musical")
        titulo.setObjectName("title")
        raiz.addWidget(titulo)
        self.resumo = QLabel()
        self.resumo.setTextFormat(Qt.PlainText)
        self.resumo.setWordWrap(True)
        raiz.addWidget(self.resumo)
        raiz.addWidget(dica("Um minuto da mesma música conta a favor do artista; pular logo no começo, contra. "
                            f"Diga o estilo dos que faltam para {app.nome} aprender a gostar também."))
        self.area = QScrollArea()
        self.area.setWidgetResizable(True)
        self.area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        raiz.addWidget(self.area, 1)
        self.tudo = QPushButton("Esquecer todo o gosto musical")
        self.tudo.setAutoDefault(False)
        self.tudo.clicked.connect(self._esquecer_tudo)
        raiz.addWidget(self.tudo)
        self.montar()

    def _esquecer_tudo(self):
        self.app.esquecer_gosto_musical()
        self.montar()

    def _esquecer(self, artista):
        """Tira um artista e as músicas dele."""
        self.app.gosto_musical.pessoa.esquecer_artista(artista)
        self.app.gosto_musical.pessoa.salvar()
        self.montar()

    def _definir(self, artista, estilo):
        """Você disse o estilo: vale mais que a lista."""
        pessoa = self.app.gosto_musical.pessoa
        pessoa.classificar(artista, estilo)
        pessoa.salvar()
        self._resumir()

    def _resumir(self):
        gosto = self.app.gosto_musical
        self.resumo.setText(resumo_musical(gosto.pessoa, gosto.pet, self.app.nome))

    def montar(self):
        """Refaz a lista."""
        self._resumir()
        artistas = self.app.gosto_musical.pessoa.artistas
        conteudo = QWidget()
        conteudo.setObjectName("conteudo")
        coluna = QVBoxLayout(conteudo)
        coluna.setContentsMargins(0, 0, 8, 0)
        coluna.setSpacing(8)
        if not artistas:
            coluna.addWidget(dica("Ele ainda não ouviu nenhum artista por tempo suficiente."))
        for nome, valor, vezes, estilo in sorted(artistas.values(), key=lambda i: (-i[1], i[0])):
            linha = QHBoxLayout()
            rotulo = QLabel(nome if len(nome) <= 26 else nome[:25] + "…")
            rotulo.setTextFormat(Qt.PlainText)
            rotulo.setToolTip(nome.replace("<", "&lt;"))
            linha.addWidget(rotulo)
            linha.addWidget(dica(f"{vezes}x" if valor >= 0 else "você pula"), 1)
            escolha = Lista()
            escolha.setAccessibleName(f"Estilo de {nome}")
            if estilo is None:
                escolha.addItem(SEM_ESTILO, None)
            for qual, texto in ESTILOS.items():
                escolha.addItem(texto, qual)
            escolha.setCurrentIndex(escolha.findData(estilo) if estilo else 0)
            escolha.activated.connect(lambda i, e=escolha, n=nome: e.itemData(i) and self._definir(n, e.itemData(i)))
            linha.addWidget(escolha)
            botao = QPushButton("Esquecer")
            botao.setAutoDefault(False)
            botao.setAccessibleName(f"Esquecer {nome}")
            botao.clicked.connect(lambda _=False, n=nome: self._esquecer(n))
            linha.addWidget(botao)
            coluna.addLayout(linha)
        coluna.addStretch(1)
        self.area.setWidget(conteudo)
        self.tudo.setVisible(bool(artistas))
