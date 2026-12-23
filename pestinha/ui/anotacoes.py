"""
ANOTAÇÕES - a janela das notas rápidas: escrever, copiar e apagar.

Quem guarda é core/anotacoes.py.
"""

import time

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea, QVBoxLayout, QWidget

from .. import config
from ..core.anotacoes import NOTA_MAXIMA, NOTAS_MAXIMO
from ..core.lembretes import por_extenso
from .estilo import FOLHA
from .lembretes import dica


class JanelaAnotacoes(QDialog):
    """O campo de escrever em cima e as notas embaixo, a mais nova primeiro."""

    def __init__(self, anotacoes):
        """`anotacoes` é o Anotacoes do app."""
        super().__init__()
        self.anotacoes = anotacoes
        self.setWindowTitle(f"{config.APP_NOME} · Anotações")
        self.setStyleSheet(FOLHA)
        self.setMinimumSize(420, 300)
        self.resize(480, 440)
        raiz = QVBoxLayout(self)
        raiz.setSpacing(12)
        raiz.setContentsMargins(18, 16, 18, 18)
        titulo = QLabel("Anotações")
        titulo.setObjectName("title")
        raiz.addWidget(titulo)
        linha = QHBoxLayout()
        self.texto = QLineEdit()
        self.texto.setMaxLength(NOTA_MAXIMA)
        self.texto.setPlaceholderText("Escreva e aperte Enter")
        self.texto.setAccessibleName("Texto da anotação")
        linha.addWidget(self.texto, 1)
        self.guardar = QPushButton("Guardar")
        self.guardar.setObjectName("start")
        self.guardar.setDefault(True)
        self.guardar.clicked.connect(self.adicionar)
        linha.addWidget(self.guardar)
        raiz.addLayout(linha)
        self.aviso = dica("")
        raiz.addWidget(self.aviso)
        self.area = QScrollArea()
        self.area.setWidgetResizable(True)
        self.area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        raiz.addWidget(self.area, 1)
        self._montar()
        self.texto.setFocus()

    def adicionar(self):
        """Guarda a nota. Se não der, o texto continua no campo e a janela diz o motivo."""
        if not self.texto.text().strip():
            return
        cheia = len(self.anotacoes.notas) >= NOTAS_MAXIMO
        if self.anotacoes.adicionar(self.texto.text(), time.time()):
            self.texto.clear()
            self._montar()
        else:
            self.aviso.setText(f"A lista está cheia ({NOTAS_MAXIMO}). Apague uma para guardar outra." if cheia
                               else "Não consegui gravar. O texto continua no campo.")
        self.texto.setFocus()

    def _apagar(self, id_):
        """Apaga uma nota e refaz a lista."""
        self.anotacoes.remover(id_)
        self._montar()

    def _copiar(self, texto, botao):
        """Copia a nota e confirma no próprio botão."""
        QGuiApplication.clipboard().setText(texto)
        botao.setText("Copiado")
        QTimer.singleShot(1500, botao, lambda: botao.setText("Copiar"))

    def _montar(self):
        """Refaz a lista de notas."""
        notas = self.anotacoes.notas
        self.aviso.setText("Ficam só neste computador, e o pet não lê." if notas else
                           "Nada anotado ainda. As notas ficam só neste computador, e o pet não lê.")
        conteudo = QWidget()
        conteudo.setObjectName("conteudo")
        coluna = QVBoxLayout(conteudo)
        coluna.setContentsMargins(0, 0, 8, 0)
        coluna.setSpacing(12)
        agora = time.time()
        for nota in notas:
            linha = QHBoxLayout()
            textos = QVBoxLayout()
            textos.setSpacing(1)
            rotulo = QLabel(nota.texto)
            rotulo.setTextFormat(Qt.PlainText)
            rotulo.setWordWrap(True)
            textos.addWidget(rotulo)
            textos.addWidget(dica(por_extenso(nota.quando, agora)))
            linha.addLayout(textos, 1)
            copiar = QPushButton("Copiar")
            copiar.setAutoDefault(False)
            copiar.setAccessibleName(f"Copiar a anotação {nota.texto[:40]}")
            copiar.clicked.connect(lambda _=False, t=nota.texto, b=copiar: self._copiar(t, b))
            apagar = QPushButton("Apagar")
            apagar.setAutoDefault(False)
            apagar.setAccessibleName(f"Apagar a anotação {nota.texto[:40]}")
            apagar.clicked.connect(lambda _=False, i=nota.id: self._apagar(i))
            linha.addWidget(copiar, 0, Qt.AlignTop)
            linha.addWidget(apagar, 0, Qt.AlignTop)
            coluna.addLayout(linha)
        coluna.addStretch(1)
        self.area.setWidget(conteudo)
