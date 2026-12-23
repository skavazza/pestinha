"""
LEMBRETES - a janela em que você cria lembretes, começa uma sessão de foco e liga os avisos de pausa.

Só mostra e pede: quem guarda é core/lembretes.py e quem entrega é mind/lembretes_ctl.py.
"""

import datetime
import time

from PySide6.QtCore import QEvent, Qt, QTime, QTimer
from PySide6.QtWidgets import (QDialog, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QPushButton,
                               QScrollArea, QTimeEdit, QVBoxLayout, QWidget)

from .. import config
from ..core.lembretes import LEMBRETES_MAXIMO, TEXTO_MAXIMO, por_extenso, proximo_horario
from .estilo import FOLHA, Lista

QUANDO = [("Em 5 minutos", 5), ("Em 10 minutos", 10), ("Em 15 minutos", 15), ("Em 30 minutos", 30),
          ("Em 1 hora", 60), ("Em 2 horas", 120), ("Às...", 0)]
FOCOS = (25, 50)
LISTA_ALTURA = 200              # px
LISTA_MINIMA = 70
PAUSAS = [("Desligado", 0), ("A cada 30 minutos", 30), ("A cada 1 hora", 60), ("A cada 1h30", 90),
          ("A cada 2 horas", 120)]


def dica(texto):
    """Um texto pequeno de explicação."""
    rotulo = QLabel(texto)
    rotulo.setObjectName("hint")
    rotulo.setWordWrap(True)
    rotulo.setTextFormat(Qt.PlainText)
    return rotulo


class JanelaLembretes(QDialog):
    """Três cartões: lembretes, sessão de foco e pausas."""

    def __init__(self, controlador, nome):
        """`controlador` é o LembretesController do app; `nome`, o do pet."""
        super().__init__()
        self.ctl = controlador
        self.agenda = controlador.agenda
        self.mostrados = None                       # o que a lista está mostrando, para não refazer à toa
        self.setWindowTitle(f"{config.APP_NOME} · Lembretes e foco")
        self.setStyleSheet(FOLHA)
        self.setMinimumWidth(460)
        raiz = QVBoxLayout(self)
        raiz.setSpacing(12)
        raiz.setContentsMargins(18, 16, 18, 18)
        titulo = QLabel("Lembretes e foco")
        titulo.setObjectName("title")
        raiz.addWidget(titulo)
        raiz.addWidget(dica(f"{nome} traz um post-it azul na hora marcada. Se não estiver na tela, sai uma notificação. "
                            "Com o programa fechado nada avisa; o que venceu aparece quando você abrir."))
        raiz.addWidget(self._cartao_lembretes())
        raiz.addWidget(self._cartao_foco(nome))
        raiz.addWidget(self._cartao_pausas())

        self.relogio = QTimer(self)
        self.relogio.timeout.connect(self.atualizar)
        self.relogio.start(1000)
        self.atualizar()
        self.texto.setFocus()

    # ---------------- cartões ----------------

    def _cartao_lembretes(self):
        """O texto, quando avisar e a lista do que está marcado."""
        cartao = QGroupBox("Lembretes")
        coluna = QVBoxLayout(cartao)
        self.texto = QLineEdit()
        self.texto.setMaxLength(TEXTO_MAXIMO)
        self.texto.setPlaceholderText("Do que você quer lembrar?")
        self.texto.setAccessibleName("Texto do lembrete")
        self.texto.textChanged.connect(self.atualizar)
        coluna.addWidget(self.texto)

        linha = QHBoxLayout()
        self.quando = Lista()
        self.quando.setAccessibleName("Quando avisar")
        for rotulo, minutos in QUANDO:
            self.quando.addItem(rotulo, minutos)
        self.quando.setCurrentIndex(3)
        self.quando.currentIndexChanged.connect(self.atualizar)
        linha.addWidget(self.quando, 1)
        self.hora = QTimeEdit(QTime.currentTime().addSecs(3600))
        self.hora.setAccessibleName("Horário")
        self.hora.setDisplayFormat("HH:mm")
        self.hora.timeChanged.connect(self.atualizar)
        linha.addWidget(self.hora)
        self.criar = QPushButton("Lembrar")
        self.criar.setObjectName("start")
        self.criar.setDefault(True)                 # Enter no texto também cria
        self.criar.clicked.connect(self.adicionar)
        linha.addWidget(self.criar)
        coluna.addLayout(linha)
        self.previsao = dica("")
        coluna.addWidget(self.previsao)

        self.area = QScrollArea()
        self.area.setWidgetResizable(True)
        self.area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        coluna.addWidget(self.area)
        return cartao

    def _cartao_foco(self, nome):
        """Começar ou encerrar o foco, com o tempo que falta."""
        cartao = QGroupBox("Sessão de foco")
        coluna = QVBoxLayout(cartao)
        coluna.addWidget(dica(f"{nome} não faz travessuras nesse tempo, tenta trabalhar junto no notebook e avisa no fim."))
        linha = QHBoxLayout()
        self.estado_foco = QLabel()
        linha.addWidget(self.estado_foco, 1)
        self.focos = []
        for minutos in FOCOS:
            botao = QPushButton(f"{minutos} minutos")
            botao.setAutoDefault(False)
            botao.clicked.connect(lambda _=False, m=minutos: self._focar(m))
            linha.addWidget(botao)
            self.focos.append(botao)
        self.encerrar = QPushButton("Encerrar")
        self.encerrar.setAutoDefault(False)
        self.encerrar.clicked.connect(self._encerrar)
        linha.addWidget(self.encerrar)
        coluna.addLayout(linha)
        return cartao

    def _cartao_pausas(self):
        """O intervalo dos avisos de água e descanso para os olhos."""
        cartao = QGroupBox("Água e descanso para os olhos")
        coluna = QVBoxLayout(cartao)
        coluna.addWidget(dica("Não interrompe a sessão de foco. Se você ficar 5 minutos longe, a contagem recomeça."))
        self.pausas = Lista()
        self.pausas.setAccessibleName("Intervalo dos avisos de pausa")
        for rotulo, minutos in PAUSAS:
            self.pausas.addItem(rotulo, minutos)
        atual = self.agenda.pausa_minutos
        if self.pausas.findData(atual) < 0:         # intervalo escrito à mão no arquivo
            self.pausas.addItem(f"A cada {atual} minutos", atual)
        self.pausas.setCurrentIndex(self.pausas.findData(atual))
        self.pausas.currentIndexChanged.connect(
            lambda _i: self.ctl.definir_pausas(self.pausas.currentData(), time.time()))
        coluna.addWidget(self.pausas)
        return cartao

    # ---------------- ações ----------------

    def horario(self, agora):
        """Quando o lembrete vai avisar, com o que está escolhido na janela."""
        minutos = self.quando.currentData()
        if minutos:
            return agora + minutos * 60
        return proximo_horario(self.hora.time().hour(), self.hora.time().minute(), agora)

    def adicionar(self):
        """Cria o lembrete e limpa o texto para o próximo."""
        if self.agenda.adicionar(self.texto.text(), self.horario(time.time())):
            self.texto.clear()
        self.atualizar()
        self.texto.setFocus()

    def _focar(self, minutos):
        """Começa o foco."""
        self.ctl.iniciar_foco(minutos, time.time())
        self.atualizar()

    def _encerrar(self):
        """Encerra o foco antes da hora."""
        self.agenda.encerrar_foco()
        self.atualizar()

    def _apagar(self, id_):
        """Apaga um lembrete da lista."""
        self.ctl.remover(id_)
        self.atualizar()

    # ---------------- desenho ----------------

    def atualizar(self, *_):
        """Acerta os textos e os botões com o relógio e a agenda."""
        agora = time.time()
        cheia = len(self.agenda.lembretes) >= LEMBRETES_MAXIMO
        self.hora.setVisible(not self.quando.currentData())
        self.criar.setEnabled(bool(self.texto.text().strip()) and not cheia)
        self.previsao.setText(f"A lista está cheia ({LEMBRETES_MAXIMO}). Apague um para criar outro." if cheia
                              else f"Aviso {por_extenso(self.horario(agora), agora)}.")

        falta = self.agenda.foco_restante(agora)
        self.estado_foco.setText(
            f"Até {datetime.datetime.fromtimestamp(self.agenda.foco_fim):%H:%M} · faltam {-(-int(falta) // 60) or 1} min"
            if falta else "Por quanto tempo?")
        for botao in self.focos:
            botao.setVisible(not falta)
        self.encerrar.setVisible(bool(falta))

        itens = [(item.id, item.texto, por_extenso(item.quando, agora), item.quando <= agora)
                 for item in self.agenda.lembretes]
        if itens != self.mostrados:
            self.mostrados = itens
            self._montar_lista(itens)

    def _montar_lista(self, itens):
        """Refaz as linhas da lista: o texto, quando avisa e o botão de apagar."""
        conteudo = QWidget()
        conteudo.setObjectName("lista")
        conteudo.setStyleSheet("QWidget#lista { background: transparent; }")
        coluna = QVBoxLayout(conteudo)
        coluna.setContentsMargins(0, 4, 8, 0)
        for id_, texto, quando, venceu in itens:
            linha = QHBoxLayout()
            textos = QVBoxLayout()
            textos.setSpacing(1)
            rotulo = QLabel(texto)
            rotulo.setTextFormat(Qt.PlainText)
            rotulo.setWordWrap(True)
            textos.addWidget(rotulo)
            textos.addWidget(dica(quando + (" · esperando você ver" if venceu else "")))
            linha.addLayout(textos, 1)
            apagar = QPushButton("Apagar")
            apagar.setAutoDefault(False)
            apagar.setAccessibleName(f"Apagar o lembrete {texto}")
            apagar.clicked.connect(lambda _=False, i=id_: self._apagar(i))
            linha.addWidget(apagar, 0, Qt.AlignTop)
            coluna.addLayout(linha)
        coluna.addStretch(1)
        self.area.setWidget(conteudo)
        self.area.setStyleSheet("QScrollArea, QWidget#qt_scrollarea_viewport { background: transparent; }")
        self.area.setVisible(bool(itens))
        QTimer.singleShot(0, self._ajustar_altura)

    def _ajustar_altura(self):
        """A lista cresce com o conteúdo (um texto pode ocupar duas linhas) até LISTA_ALTURA; daí em diante, rola."""
        if self.mostrados:
            largura = self.area.viewport().width()
            self.area.setFixedHeight(min(LISTA_ALTURA, self.area.widget().layout().heightForWidth(largura) + 2))
        QTimer.singleShot(0, self._ajustar_janela)      # só depois de os cartões saberem da altura nova

    def _ajustar_janela(self):
        """Janela do tamanho do conteúdo; em tela baixa, quem encolhe é a lista. (adjustSize para em 2/3 da tela.)"""
        altura = self.layout().totalHeightForWidth(self.width())
        sobra = altura - (self.screen().availableGeometry().height() - 50)       # 50: a barra de título
        if sobra > 0 and self.mostrados:
            encolhida = max(LISTA_MINIMA, self.area.height() - sobra)
            altura -= self.area.height() - encolhida
            self.area.setFixedHeight(encolhida)
        self.resize(self.width(), altura)

    def changeEvent(self, event):
        """Ao voltar para a janela, acerta na hora (o relógio dela pode ter dormido junto com o computador)."""
        super().changeEvent(event)
        if event.type() == QEvent.ActivationChange and self.isActiveWindow():
            self.atualizar()
