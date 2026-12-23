"""
ANOTAÇÕES - a janela das notas rápidas: escrever, copiar, apagar e escolher quais o pet pode ler.

Quem guarda é core/anotacoes.py; o que o pet faz com as liberadas é de mind/notas_ctl.py. Uma nota com data, como
"dentista amanhã às 15h", faz a janela oferecer um lembrete.
"""

import time

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (QCheckBox, QDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea,
                               QVBoxLayout, QWidget)

from .. import config
from ..core.anotacoes import NOTA_MAXIMA, NOTAS_MAXIMO, e_tarefa
from ..core.datas import achar
from ..core.lembretes import TEXTO_MAXIMO, por_extenso
from ..core.pendencia import prazo
from .estilo import FOLHA
from .lembretes import dica


class JanelaAnotacoes(QDialog):
    """O campo de escrever em cima e as notas embaixo, a mais nova primeiro."""

    def __init__(self, anotacoes, ao_mudar=lambda: None, criar_lembrete=lambda texto, quando: None,
                 comenta=lambda: False):
        """
        `anotacoes` é o Anotacoes do app; `ao_mudar`, chamado quando o pet deixa de poder ler algo;
        `criar_lembrete(texto, quando)`, None se não couber; `comenta()`, se as falas da IA local estão ligadas.
        """
        super().__init__()
        self.anotacoes, self.ao_mudar = anotacoes, ao_mudar
        self.criar_lembrete, self.comenta = criar_lembrete, comenta
        self.oferta = None                          # (texto, quando) do lembrete oferecido
        self.setWindowTitle(f"{config.APP_NOME} · Anotações")
        self.setStyleSheet(FOLHA)
        self.setMinimumSize(460, 340)
        self.resize(540, 520)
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
        self.faixa = QWidget()
        linha = QHBoxLayout(self.faixa)
        linha.setContentsMargins(0, 0, 0, 0)
        self.pergunta = QLabel()
        self.pergunta.setTextFormat(Qt.PlainText)
        self.pergunta.setWordWrap(True)
        linha.addWidget(self.pergunta, 1)
        for rotulo, acao in (("Criar lembrete", self._criar_lembrete), ("Agora não", lambda: self._oferecer(None))):
            botao = QPushButton(rotulo)
            botao.setAutoDefault(False)
            botao.clicked.connect(acao)
            linha.addWidget(botao)
        self.faixa.hide()
        raiz.addWidget(self.faixa)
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
            self._oferecer(achar(self.texto.text(), time.time()))
            self.texto.clear()
            self._montar()
        else:
            self.aviso.setText(f"A lista está cheia ({NOTAS_MAXIMO}). Apague uma para guardar outra." if cheia
                               else "Não consegui gravar. O texto continua no campo.")
        self.texto.setFocus()

    def _apagar(self, id_):
        """Apaga uma nota, com o que o pet fez com ela, e refaz a lista."""
        self._mudar(self.anotacoes.remover(id_))

    def _mudar(self, gravou):
        """Uma nota mudou: o pet fica sabendo e a lista é refeita. Se não gravou, a janela avisa."""
        self.ao_mudar()
        QTimer.singleShot(0, self, lambda: self._montar(None if gravou else "Não consegui gravar a mudança."))

    def _oferecer(self, oferta):
        """Mostra a oferta de lembrete, ou a esconde com None."""
        self.oferta = oferta
        self.faixa.setVisible(oferta is not None)
        if oferta:
            self.pergunta.setText(f"Lembrete: {oferta[0][:TEXTO_MAXIMO]}, {por_extenso(oferta[1], time.time())}?")

    def _criar_lembrete(self):
        """A pessoa aceitou: na hora marcada o pet traz o post-it azul."""
        texto, quando = self.oferta
        self._oferecer(None)
        if quando <= time.time():
            self.aviso.setText("Essa hora já passou.")
        elif self.criar_lembrete(texto, quando):
            self.aviso.setText(f"Lembrete criado: {por_extenso(quando, time.time())}, num post-it.")
        else:
            self.aviso.setText("Não deu para criar: a lista de lembretes está cheia.")

    def _copiar(self, texto, botao):
        """Copia a nota e confirma no próprio botão."""
        QGuiApplication.clipboard().setText(texto)
        botao.setText("Copiado")
        QTimer.singleShot(1500, botao, lambda: botao.setText("Copiar"))

    def _explicacao(self):
        """O que o pet lê e o que faz com isso, sem rodeios."""
        notas = self.anotacoes.notas
        texto = "As notas ficam só neste computador. O pet só lê as que você marcar."
        if not notas:
            return "Nada anotado ainda. " + texto
        if not any(n.pode_ler for n in notas):
            return texto
        return (f"{texto} O assunto delas aparece em post-its na tela, à vista de quem estiver por perto. Tarefas, "
                "como \"terminar o relatório\", pesam para ele: quanto mais antigas, importantes ou perto do prazo, "
                "mais ele cobra, até você clicar em Feito." +
                ("" if self.comenta() else " Para ele comentar os outros assuntos, ligue Travessuras, Deixar bilhetes "
                                           "e Falas com IA local nas Configurações."))

    def _controles(self, nota):
        """A caixa "O pet pode ler" e, nas tarefas que ele lê, o botão Feito."""
        linha = QHBoxLayout()
        caixa = QCheckBox("O pet pode ler")
        caixa.setChecked(nota.pode_ler)
        caixa.setAccessibleName(f"O pet pode ler a anotação {nota.texto[:40]}")
        caixa.toggled.connect(lambda on, i=nota.id: self._mudar(self.anotacoes.permitir(i, on, time.time())))
        linha.addWidget(caixa)
        linha.addStretch(1)
        if nota.pode_ler and e_tarefa(nota.texto):
            if not nota.feita:
                marca = QCheckBox("Importante")
                marca.setChecked(nota.importante)
                marca.setAccessibleName(f"Importante: {nota.texto[:40]}")
                marca.toggled.connect(lambda on, i=nota.id: self._mudar(self.anotacoes.alterar(i, importante=on)))
                linha.insertWidget(1, marca)
            feito = QPushButton("Reabrir" if nota.feita else "Feito")
            feito.setAutoDefault(False)
            feito.setAccessibleName(f"{feito.text()}: {nota.texto[:40]}")
            feito.clicked.connect(lambda _=False, n=nota: self._mudar(
                self.anotacoes.marcar_feita(n.id, not n.feita, time.time())))
            linha.addWidget(feito)
        return linha

    def _montar(self, aviso=None):
        """Refaz a lista de notas. `aviso` entra no lugar da explicação."""
        notas = self.anotacoes.notas
        self.aviso.setText(aviso or self._explicacao())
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
            estado = ""
            if nota.pode_ler and e_tarefa(nota.texto):
                limite = prazo(nota)
                estado = " · feito" if nota.feita else " · ele cobra" + (
                    f", prazo {por_extenso(limite, agora)}" if limite else "")
            textos.addWidget(dica(por_extenso(nota.quando, agora) + estado))
            textos.addLayout(self._controles(nota))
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
